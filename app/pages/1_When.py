"""W1 When: forecasting daily reports, and what the 1st of the month does to the model.

Every number in the text comes from workflows/w1_when/outputs/results.json or is recomputed live
from the small daily_counts table; no model is refitted here.
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.paths import CORE_END, CORE_START, TRANSITION_DATE, ROOT  # noqa: E402
from workflows.w1_when import data, figures, heaping  # noqa: E402
from workflows.w1_when.forecast import HORIZON  # noqa: E402

st.set_page_config(page_title="W1 When", layout="wide")
CORE = slice(CORE_START, CORE_END)
ALL = "All families"
YEARS = f"{CORE_START[:4]}-{CORE_END[:4]}"
GAP_YEAR = TRANSITION_DATE[:4]


# ---------- cached loaders ----------

@st.cache_data
def results() -> dict:
    return data.results()


@st.cache_data
def daily_counts() -> pd.DataFrame:
    return data.daily_counts()


@st.cache_data
def series() -> pd.DataFrame:
    return data.daily_series()


@st.cache_data
def family_series(family: str) -> pd.Series:
    return data.family_series(family)


@st.cache_data
def tables() -> dict:
    return {"decomposition": data.decomposition("raw"), "rolling": data.rolling_forecasts(),
            "by_day": data.signed_error_by_day(), "family_ratios": data.family_ratios(),
            "idtheft": data.idtheft_share(), "occ": data.counterfactual_occurrence(),
            "rep": data.counterfactual_report(), "metrics": data.metrics(),
            "division_ratio": data.division_month_ratio()}


@st.cache_data
def live_deheap(reliable_days: int, method: str, family: str) -> dict:
    """Re-run the transformation on the small counts table with the chosen settings."""
    counts = daily_counts()
    if family != ALL:
        counts = counts[counts["crime_family"] == family]
    daily, ledger = heaping.deheap(counts, reliable_days, method)
    raw, adjusted = heaping.total(daily, "raw")[CORE], heaping.total(daily, "adjusted")[CORE]
    core_ledger = ledger[ledger["month"] <= CORE_END[:7]]
    return {"raw": raw, "adjusted": adjusted, "naive": heaping.naive_flatten(raw),
            "moved": float(core_ledger["heap"].sum()), "records": float(raw.sum()),
            "ledger": core_ledger.sort_values("heap", ascending=False).head(10)}


r = results()
t = tables()
h, f = r["heaping"], r["forecast"]
cf = r["counterfactual_2024"]["occurrence_clock"]
cp = r["changepoints"]
metrics = {m["variant"]: m for m in f["metrics"]}
buckets = {row["delay_bucket"]: row for row in h["delay_bucket_ratios"]}
transition = pd.Timestamp(TRANSITION_DATE).strftime("%d %B %Y").lstrip("0")

st.title("W1 When: can daily reports be forecast?")
st.image(str(ROOT / "workflows/w1_when/figures/w1_12_workflow.png"), width="stretch")

# ---------- iteration 1 ----------
st.header("Iteration 1: a first look and a first model")
families = [ALL] + sorted(t["family_ratios"]["crime_family"].unique())
family = st.selectbox("Crime family for the raw series view", families, key="iter1_family")
if family == ALL:  # 70% width: the first screen keeps the webcam corner (bottom right) clear
    st.columns([0.7, 0.3])[0].plotly_chart(figures.fig_decomposition(t["decomposition"]), width="stretch")
    st.caption("A robust weekly STL splits the daily total into trend (13-week window), weekly part and "
               "remainder. The 1sts of the month (marked) stand out in the remainder.")
else:
    st.plotly_chart(figures.fig_family_series(family_series(family), family), width="stretch")
    st.caption(f"Raw daily reports for one family, with a {HORIZON}-day mean; the 1sts of the month are marked.")

m1 = metrics["b_dhr_raw"]
st.plotly_chart(figures.fig_forecast_2023(t["rolling"][t["rolling"]["variant"] == "b_dhr_raw"]),
                width="stretch")
st.caption(f"M1 (harmonic regression with K={f['spec']['k']} yearly pair(s) and {f['spec']['order']} errors), "
           f"refitted every {HORIZON} days through {CORE_END[:4]}: mean absolute error {m1['mae']:.1f} reports a day, "
           f"against {metrics['a_snaive_raw']['mae']:.1f} for the seasonal-naive baseline.")

# ---------- diagnostic ----------
st.header("Iteration 1, view of the model: where does the model go wrong?")
c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(figures.fig_error_by_day(t["by_day"]["b_dhr_raw"], m1["sq_error_share_day1"]),
                    width="stretch")
    st.caption(f"The 1st alone carries {m1['sq_error_share_day1']:.0%} of M1's squared error. "
               "Days 2 and 3 are also under-forecast.")
with c2:
    st.plotly_chart(figures.fig_delay_gradient(pd.DataFrame(h["delay_bucket_ratios"])), width="stretch")
    st.caption(f"For same-day reports the 1st is {buckets['0']['day1_not_jan']:.2f} times a mid-month day, "
               f"like the 2nd ({buckets['0']['day2']:.2f}). For reports filed over a year late it is "
               f"{buckets['>365']['day1_not_jan']:.1f} times, and 1 January {buckets['>365']['jan1']:.0f} times.")
st.plotly_chart(figures.fig_family_split(t["family_ratios"]), width="stretch")
st.caption("Late reports pile onto the 1st in every family. Prompt identity-theft reports are raised on "
           "days 1, 2 and 3 alike: a real start-of-month stream, not a default date.")
st.success(f"**K1.** The model's largest errors fall on the 1st. Split by reporting delay, the spike is "
           f"two things: in late reports the 1st stands alone ({buckets['>365']['day1_not_jan']:.1f} times the "
           f"reference for reports over a year late), a default date; in prompt reports days 1-3 rise together, "
           f"mostly identity theft and fraud, a real stream.")

# ---------- feedback loop ----------
st.header("Feedback loop: de-heap the recalled dates")
st.markdown("Records filed promptly keep their date. For later records, per crime family and month, the 1st "
            "is compared with the 2nd and 3rd; the excess is spread back over the month (and the extra on "
            "1 January over the year). The 15th is treated the same way.")
k1, k2, k3 = st.columns(3)
reliable_days = k1.radio("Prompt (reliable) if filed within", [1, 7, 30], index=1, horizontal=True,
                         format_func=lambda d: f"{d} day{'s' if d > 1 else ''}", key="reliable_days")
method = k2.radio("Heap goes", ["proportional", "uniform", "drop"], horizontal=True, key="method",
                  help="proportional: in proportion to the other days; uniform: equally; drop: removed")
live_family = k3.selectbox("Crime family", families, key="live_family")
live = live_deheap(reliable_days, method, live_family)

before = {d: heaping.heaping_index(live["raw"], d) for d in (1, 15)}
after = {d: heaping.heaping_index(live["adjusted"], d) for d in (1, 15)}
u_before, u_after = heaping.uniformity_test(live["raw"]), heaping.uniformity_test(live["adjusted"])
s1, s2, s3, s4 = st.columns(4)
s1.metric(f"Records moved, {YEARS}", f"{live['moved']:,.0f}", f"{live['moved'] / live['records']:.2%} of records",
          delta_color="off", delta_arrow="off")
s2.metric("Day-1 index", f"{after[1]['index']:.2f}", f"from {before[1]['index']:.2f}", delta_color="off", delta_arrow="off")
s3.metric("Day-15 index", f"{after[15]['index']:.2f}", f"from {before[15]['index']:.2f}", delta_color="off", delta_arrow="off")
s4.metric("Uniformity effect size", f"{u_after['effect_size']:.4f}", f"from {u_before['effect_size']:.4f}",
          delta_color="off", delta_arrow="off")
st.plotly_chart(figures.fig_profile(live["raw"], live["adjusted"], live["naive"]), width="stretch")
st.caption("De-heaping lowers the 1st and the 15th but leaves the start-of-month rise on days 2-3. The naive "
           "flatten pushes every 1st down to the mid-month level, removing the real stream as well.")
st.info("These controls update the de-heaping preview above. The forecast, error and coverage panels below "
        "use the saved run: all families, the 7-day cut-off and proportional redistribution.")
with st.expander("Largest heaps moved (recalled records only)"):  # folded: keeps the demo screen clear
    st.dataframe(live["ledger"].round(1), hide_index=True, width="stretch")

# ---------- iteration 2 ----------
st.header("Iteration 2: the same model on de-heaped data")
st.plotly_chart(figures.fig_error_before_after(t["by_day"]), width="stretch")
m2 = metrics["d_dhr_adjusted"]
st.caption(f"The share of squared error on the 1st falls from {m1['sq_error_share_day1']:.0%} (M1) to "
           f"{m2['sq_error_share_day1']:.0%} (M2); the rise on days 2-3 is real and stays.")
table = t["metrics"].set_index("variant")
st.dataframe(table.round(3), width="stretch")
fair = f["fair_comparison"]["m1_raw_vs_drop"]
best = min(f["fair_comparison"]["all_variants"], key=f["fair_comparison"]["all_variants"].get)
st.caption(f"Fair comparison (every variant scored against the raw series on reference days): M1 "
           f"{fair['b_dhr_raw']:.2f}, de-heaped with heaps dropped {fair['e_dhr_adjusted_drop']:.2f}, best "
           f"{best} {f['fair_comparison']['all_variants'][best]:.2f}. The variants are close on ordinary days; "
           f"de-heaping removes the 1st-of-month error and no residual autocorrelation is detected (Ljung-Box p "
           f"{metrics['b_dhr_raw']['ljung_box_p_lag14']:.3f} for M1, {m2['ljung_box_p_lag14']:.3f} for M2).")

st.plotly_chart(figures.fig_idtheft_stream(t["idtheft"], cp["idtheft_days_1_3_share"]["segments"]),
                width="stretch")
segs = cp["idtheft_days_1_3_share"]["segments"]
peak = max(segs, key=lambda s: s["mean"])
st.caption(f"Prompt identity-theft and fraud reports dated on days 1-3: about {segs[0]['mean']:.0%} until "
           f"{segs[0]['end'][:7]}, a peak of {peak['mean']:.0%} from {peak['start'][:7]} to {peak['end'][:7]}.")

phi = cf["calibration"]["phi_reliable"]["phi"]
st.plotly_chart(figures.fig_counterfactual(t["occ"], t["rep"], cp["occurrence_clock"]["segments"],
                                           cp["report_clock"]["segments"], phi), width="stretch")
a, b = cf["scenarios"]["a"], cf["scenarios"]["b"]
st.caption(f"Expected {GAP_YEAR} records (calibrated on reliable records before the transition, phi = {phi:.3f}): "
           f"{b['expected']:,.0f}; the legacy file holds {cf['actual_total']:,.0f}. The first break is on "
           f"{cp['occurrence_clock']['break_dates'][0]} by occurrence date and "
           f"{cp['report_clock']['break_dates'][0]} by report date; the transition was on {transition}.")
st.dataframe(pd.DataFrame(cf["monthly"]).set_index("month")[["expected_b", "lo95_b", "hi95_b", "actual", "coverage_b"]]
             .round(3), width="stretch")

rollout = r["rollout_by_bureau"]
by_break = sorted(rollout, key=lambda name: rollout[name]["first_break"])
coverage = r["coverage_by_family"]
by_cov = sorted(coverage, key=lambda name: coverage[name]["coverage"])
rc = r["counterfactual_2024"]["report_clock"]
window = f"{pd.Timestamp(rc['stable_window'][0]):%b}-{pd.Timestamp(rc['stable_window'][1]):%b %Y}"
phases = "; ".join(f"{name} {pd.Timestamp(rollout[name]['first_break']):%d %b}" for name in by_break)
st.subheader("Where the gap is: a bureau-by-bureau switch")
st.plotly_chart(figures.fig_rollout(t["division_ratio"], rollout), width="stretch")
st.caption(f"Each cell is a division's {GAP_YEAR} report count over the same month a year earlier. Divisions "
           f"drop bureau by bureau; the model's first break per bureau (triangle): {phases}. A month in which "
           f"a bureau switched is a mix of days before and after the switch, so its cell sits between the two "
           f"levels.")
st.subheader("What is left: a selective remnant")
st.plotly_chart(figures.fig_coverage_by_family(coverage, rc["stable_coverage_total"]), width="stretch")
low, high = by_cov[0], by_cov[-1]
st.caption(f"Share of expected reports still in the legacy file, {window} (report date): "
           f"{coverage[low]['coverage']:.2f} for {low.lower()} up to {coverage[high]['coverage']:.2f} for "
           f"{high.lower()}; {rc['stable_coverage_total']['coverage']:.2f} overall. Bands hold model parameters fixed.")

# ---------- knowledge ----------
st.header("Knowledge")
hm = h["heap_moved_core"]
st.markdown(f"""
- **Default dates.** {hm['total']:,.0f} recalled records ({hm['share_of_core_records']:.1%} of {YEARS}) sat on a
  default 1st or 15th. Moving them cuts the 1st's share of forecast error from {m1['sq_error_share_day1']:.0%} to
  {m2['sq_error_share_day1']:.0%}.
- **What a naive flatten would delete.** It would remove {h['naive_vs_ours']['idtheft_reliable_day1_excess_naive_would_move']:,.0f}
  prompt identity-theft reports from the 1st; our rule moves {h['naive_vs_ours']['idtheft_reliable_day1_moved_by_ours']:,.0f}.
- **Missing {GAP_YEAR} reports.** Model forecast: {a['missing']:,.0f} (95% band {a['missing_lo95']:,.0f} to {a['missing_hi95']:,.0f}).
  Calibrated forecast: {b['missing']:,.0f} ({b['missing_lo95']:,.0f} to {b['missing_hi95']:,.0f}). Bands hold the model
  parameters fixed.
- **When it broke.** Occurrence date: {cp['occurrence_clock']['break_dates'][0]}; report date:
  {cp['report_clock']['break_dates'][0]}; documented transition: {transition}.
- **Phased by bureau.** First breaks on the report clock: {phases}.
- **Selective by crime type.** In {window} the file holds {coverage[low]['coverage']:.0%} of expected
  {low.lower()} reports but {coverage[high]['coverage']:.0%} of {high.lower()}.
""")
st.caption("Counts are reports, not crime. The forecast measures missing coverage in the legacy file; it is "
           "not a policing tool.")
