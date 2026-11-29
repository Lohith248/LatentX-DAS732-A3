"""W3 What: does the MO field say anything the crime code does not already say?

Default numbers come from workflows/w3_what/outputs/results.json. The cleaning thresholds pick a
precomputed classifier from the threshold grid; the code lists, lift heatmap and rule table are
recomputed live from small committed tables. No model is fitted here.
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.paths import CORE_END, CORE_START, ROOT  # noqa: E402
from workflows.w3_what import data, figures  # noqa: E402
from workflows.w3_what import features as F  # noqa: E402
from workflows.w3_what.build import GRID_FREQUENCY, GRID_PURITY  # noqa: E402

st.set_page_config(page_title="W3 What", layout="wide")
YEARS = f"{CORE_START[:4]}-{CORE_END[:4]}"


@st.cache_data
def w3_results() -> dict:
    return data.results()


@st.cache_data
def w3_tables() -> dict:
    return {"stats": data.code_stats(), "counts": data.code_family_counts(), "names": data.mo_lookup(),
            "blanks": data.blank_rates(), "grid": data.threshold_grid(), "rules": data.rules(),
            "rules_before": data.rules_before(), "importance": data.importance(),
            "idtheft": data.idtheft_signature()}


r = w3_results()
t = w3_tables()
fams, names = r["families"], t["names"]
ladder = {row["set"]: row for row in r["ladder"]}
m1, m2, c = r["m1"], r["m2"], r["cleaning"]

st.title("W3 What: does the MO field say more than the crime code?")
st.image(str(ROOT / "workflows/w3_what/figures/w3_10_workflow.png"), width="stretch")

# ---------- iteration 1 ----------
st.header("Iteration 1, first visualization: unrecorded victim fields (from A1)")
st.columns([0.7, 0.3])[0].image(str(ROOT / "workflows/w3_what/figures/a1_fig26_victim_sex.png"),
                               width="stretch")  # right 30% empty for the webcam corner
st.caption(f"A1's chart of recorded victim sex by crime family (A1 report, Fig. 26), made before any A3 model. Victim "
           f"sex is not recorded for {t['blanks'].loc['Vehicle theft', 'sex_blank']:.1%} of vehicle thefts: whether a "
           f"field is filled depends on the family, so a classifier could learn the form itself.")

st.header("Iteration 1: a classifier for the crime family")
st.markdown(f"""
M1 is a gradient-boosted tree model that predicts the crime family of a record from its **context** (hour,
weekday, month, area, premise type, victim age and sex, whether the weapon field is filled, reporting delay)
and its **MO codes** ({r['data']['codes_studied']} codes on {c['min_code_records']} or more records). It is
trained on a sample of {YEARS[:4]}-2022 and tested on 2023. The list of studied codes and the purity screen use all of
2020-2023; recomputed on 2020-2022 the same 46 codes pass the purity screen (see the report's limits). Victim descent,
case status, `part` and the crime code itself are never inputs.
""")
m = st.columns(3)
m[0].metric("Accuracy, 2023", f"{m1['trees']['accuracy']:.3f}")
m[1].metric("Macro F1", f"{m1['trees']['macro_f1']:.3f}")
m[2].metric("Logistic baseline, macro F1", f"{m1['logistic']['macro_f1']:.3f}")
c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(figures.fig_confusion(m1["trees"]["confusion"], fams), width="stretch")
with c2:
    st.plotly_chart(figures.fig_importance(t["importance"]), width="stretch")
st.caption("A score this high is a warning sign: the model predicts a label that the officer wrote "
           "on the same form.")

st.header("Iteration 1, view of the model: what is the model reading?")
st.plotly_chart(figures.fig_ladder(r["ladder"]), width="stretch")
st.caption(f"Three yes/no flags (MO blank, victim age blank, victim sex blank) already reach accuracy "
           f"{ladder['flags']['accuracy']:.2f} against {ladder['majority']['accuracy']:.2f} for always guessing "
           f"the largest family. MO codes alone reach {ladder['mo']['accuracy']:.2f}.")
cv = r["blanks"]["cramers_v"]
c1, c2 = st.columns([0.45, 0.55])
with c1:
    st.plotly_chart(figures.fig_blanks(t["blanks"], cv), width="stretch")
with c2:
    st.markdown(f"""
- **Blanks are structural.** {t['blanks'].loc['Vehicle theft', 'mo_blank']:.0%} of vehicle thefts have no MO
  codes, and {r['data']['vehicle_theft_share_of_blank_mo']:.0%} of records with no MO codes are vehicle thefts
  (Cramér's V {cv['mo_blank']:.2f}).
- **The weapon field is a label.** It is filled for {t['blanks'].loc['Simple assault', 'weapon_present']:.1%}
  of simple assaults (hands and fists have a weapon code) and
  {t['blanks'].loc['Vehicle theft', 'weapon_present']:.1%} of vehicle thefts (V {cv['weapon_present']:.2f}).
- **Some codes sit almost only in one family**, most of them naming it, and a few are on almost every record.
""")
st.success("K1: the classifier reads how the form was filled in (blank fields, the weapon field, codes that sit "
           "almost only in one family), not what happened. The feedback loop removes that signal.")

st.header("Feedback loop: remove the paperwork signal")
c1, c2 = st.columns(2)
purity = c1.select_slider("Purity threshold (remove codes with this share or more in one family)", GRID_PURITY,
                          value=c["purity"], key="purity")
frequency = c2.select_slider("Frequency threshold (remove codes on more than this share of coded records)",
                             GRID_FREQUENCY, value=c["frequency"], key="frequency")
st.info("The sliders update the purity chart, the grid score and the lift chart, and filter the saved rules. The "
        "confusion matrices, the recall table and the rule scatter below use the saved run (purity 0.9, frequency 0.2).")
stats = t["stats"]
removed = F.removed_codes(stats, purity, frequency)
kept = F.kept_codes(stats, purity, frequency)
st.plotly_chart(figures.fig_purity(stats, removed, purity, frequency, names), width="stretch")
g = t["grid"].query("purity == @purity and frequency == @frequency").iloc[0]
m = st.columns([1, 1, 1, 1, 2])  # last column empty: the webcam covers the bottom-right corner of the recording
m[0].metric("Cleaned-MO model, macro F1 (grid sample)", f"{g['macro_f1']:.3f}")
m[1].metric("Codes kept", f"{len(kept)}")
m[2].metric("Removed as definitional", f"{len(removed['definitional'])}")
m[3].metric("Removed as generic", f"{len(removed['generic'])}")
with st.expander("Removed codes, with the LAPD description"):
    rem = stats[stats["code"].isin(removed["definitional"] | removed["generic"])]
    st.dataframe(rem[["code", "description", "records", "frequency", "purity", "top_family"]], hide_index=True)
st.columns([0.7, 0.3])[0].caption("Codes are removed by purity only. The LAPD descriptions show that most removed codes name the crime "
           "(for example 'ATM theft with PIN number' for identity theft) and that a few are specific acts. "
           "Vehicle theft is left out of the MO analysis because its MO field is blank by recording practice.")

# ---------- iteration 2 ----------
st.header("Iteration 2: what the cleaned codes still say")
st.columns([0.7, 0.3])[0].markdown(f"Same records for every model: coded records without vehicle theft, test on 2023 "
            f"({m2['test']:,} records). Models, tables and rules below use the default thresholds "
            f"(purity {c['purity']}, frequency {c['frequency']}); the rule table drops rules with codes removed "
            f"at the thresholds chosen above (rules for codes kept only at looser thresholds are not shown).")
m = st.columns([1, 1, 1, 0.9])  # same: keep the bottom-right corner clear
for col, (key, label) in zip(m, [("context_mo", "Context and all codes"), ("mo_all", "All codes only"),
                                 ("cleaned_mo", "Cleaned codes only (M2)")]):
    col.metric(label, f"accuracy {m2[key]['accuracy']:.2f}", f"macro F1 {m2[key]['macro_f1']:.2f}", delta_color="off", delta_arrow="off")
st.plotly_chart(figures.fig_confusion_pair(m2["mo_all"], m2["cleaned_mo"], m2["families"],
                                           ["All 215 MO codes", "Cleaned MO codes only"]), width="stretch")
rec = pd.DataFrame({"All codes": m2["mo_all"]["recall"], "Cleaned codes": m2["cleaned_mo"]["recall"],
                    "Cleaned codes, records with a code left": m2["empty_after_cleaning"]["recall_coded"]})
st.dataframe(rec.style.format("{:.2f}"), width="stretch")
empty = m2["empty_after_cleaning"]
st.caption(f"Lower accuracy is the aim here, not a failure: the cleaned model is used as a measuring instrument. "
           f"What it still separates differs in recorded behaviour; what it now confuses is told apart mainly by the codes that were removed. "
           f"Read the identity-theft column with care: {empty['share']:.1%} of records keep no cleaned code, the "
           f"model files all of them as identity theft, and {empty['by_family']['Identity theft & fraud']:.0%} of "
           f"identity-theft records are among them.")

counts = t["counts"]
fam_share = pd.Series(m2["family_shares"], index=m2["families"]).reindex(counts.columns)  # as Fig. 22
lift = counts.loc[kept].div(counts.loc[kept].sum(axis=1), axis=0) / fam_share
st.plotly_chart(figures.fig_lift(lift, names, counts.sum(axis=1)), width="stretch")

st.subheader("Association rules on the cleaned baskets")
c1, c2, c3 = st.columns(3)
min_support = c1.select_slider("Minimum support", [0.005, 0.01, 0.02, 0.05], value=0.01, key="support")
min_lift = c2.select_slider("Minimum lift", [1.5, 2.0, 3.0, 5.0], value=2.0, key="lift")
family = c3.selectbox("Rules ending in", ["Any"] + m2["families"], key="rule_family")
rules = t["rules"].query("support >= @min_support and lift >= @min_lift")
items = (rules["antecedents"] + " + " + rules["consequents"]).str.split(" + ", regex=False)
kept_set = set(kept)
rules = rules[items.map(lambda xs: all(x.startswith("family=") or x in kept_set for x in xs))]
if family != "Any":
    rules = rules[rules["consequents"] == f"family={family}"]
rules = rules.sort_values(["confidence", "lift"], ascending=False)  # FP-growth output order is not fixed
st.dataframe(rules.head(200), hide_index=True, width="stretch")
st.plotly_chart(figures.fig_rules(t["rules_before"], t["rules"], r["rules"]), width="stretch")

st.subheader("A link to W1")
idt = r["idtheft"]
st.plotly_chart(figures.fig_idtheft(t["idtheft"], names, idt["window_label"]), width="stretch")
st.caption(f"Identity-theft reports filed within a day, {idt['window_label']} (W1's peak segment, found on reports "
           f"filed within 7 days): "
           f"{idt['days_1_3']['records']:,} dated on days 1-3, {idt['days_4_28']['records']:,} on days 4-28.")

st.header("Knowledge")
rb, ra = r["rules"]["before"], r["rules"]["after"]
rc = m2["empty_after_cleaning"]["recall_coded"]
st.markdown(f"""
**K1. The classifier reads the form, not the event.** Blank flags alone reach accuracy
{ladder['flags']['accuracy']:.2f} against {ladder['majority']['accuracy']:.2f}; the weapon field is filled for
almost every assault and almost no theft; {len(c['definitional'])} of {r['data']['codes_studied']} common codes
put {c['purity']:.0%} or more of their records in one family, and most of their LAPD descriptions name the crime. A linear
baseline does as well as the trees (macro F1 {m1['logistic']['macro_f1']:.2f} against
{m1['trees']['macro_f1']:.2f}): the score is a lookup.

**K2. Without the codes that name the crime, the MO field still separates most property families.** On records
that keep a code, recall from the cleaned codes is {rc['Vandalism']:.2f} for vandalism, {rc['Simple assault']:.2f}
for simple assault, {rc['Other theft']:.2f} for other theft, {rc['Theft from vehicle']:.2f} for theft from vehicle and
{rc['Burglary']:.2f} for burglary: their codes describe what was done. Aggravated assault
({rc['Aggravated assault, robbery & homicide']:.2f}) and sex offences ({rc['Sex offences']:.2f}) are separated
much less well by the remaining codes, and identity theft's codes were almost all definitional. Confident rules (confidence 0.9
or more) that name a family fall from {rb['family_rules_conf_90']} to {ra['family_rules_conf_90']}.

**Link to W1.** The start-of-month identity-theft stream has its own codes: ATM theft with a PIN and
impersonation. A different column agrees with W1 that it is a distinct stream of reports.
""")
st.caption("MO codes record what the officer wrote on the form. Rules are co-occurrence, never a cause, and "
           "say nothing about groups of people.")
