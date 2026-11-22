"""End-to-end checks against the real data. Run after run_all.py: python tests/verify.py

Headline numbers are recomputed here with plain pandas straight from the incident parquet,
not through the W1 functions, and compared with workflows/w1_when/outputs/results.json.
Exits non-zero if any check fails.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared import paths  # noqa: E402

RESULTS = paths.ROOT / "workflows" / "w1_when" / "outputs" / "results.json"
YEAR_COUNTS = {2020: 199_847, 2021: 209_876, 2022: 235_259, 2023: 232_345, 2024: 127_567}
# Pilot literals (16 Nov) are kept only where they reproduce: the day-1 mean and the
# non-January 1sts relative to days 2-28, by delay bucket. The days 2-28 mean is 592.17 by
# definition (the pilot's 588.6 was days 3-28).
MEAN_DAY1, MEAN_DAYS_2_28 = 859.1, 592.17
REF_DAYS = [d for d in range(4, 29) if d != 15]  # W1 reference days, restated here on purpose
PILOT_BUCKET_RATIOS = {"0": 1.10, "1": 1.13, "2-7": 1.27, "8-30": 1.80, "31-365": 5.02, ">365": 8.62}
# Coordinator's hand check: Jun-Nov 2024 / Jun-Nov 2023 report counts, by crime family.
STABLE_FAMILY_RATIOS = {"Simple assault": 0.02, "Burglary": 0.04, "Aggravated assault, robbery & homicide": 0.05,
                        "Sex offences": 0.10, "Vandalism": 0.43, "Other": 0.45, "Identity theft & fraud": 0.46,
                        "Theft from vehicle": 0.70, "Other theft": 0.74, "Vehicle theft": 0.83}
# Premise families over the whole file, from A1's preprocess_stats.json.
PREMISE_TOTALS = {"Street/sidewalk/parking": 423_807, "Residence": 328_662, "Business": 164_980,
                  "Vehicle/transit": 50_342, "Other/public": 37_103}
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        failures.append(name)


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def main() -> int:
    digest = hashlib.sha256(paths.SOURCE_CSV.read_bytes()).hexdigest()
    check("source sha256", digest == paths.SOURCE_SHA256, digest[:12])

    df = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["date_occ", "delay_days", "lat"])
    check("total rows", len(df) == 1_004_894, f"{len(df):,}")
    core = df[(df["date_occ"] >= "2020-01-01") & (df["date_occ"] <= "2023-12-31")]
    check("core rows", len(core) == 877_327, f"{len(core):,}")
    years = df["date_occ"].dt.year.value_counts().to_dict()
    check("rows per year", all(years.get(y) == n for y, n in YEAR_COUNTS.items()), str(years))
    check("null-island coordinates set to NA", int(df["lat"].isna().sum()) == 2_240)

    results = json.loads(RESULTS.read_text())
    pilot = results["pilot_check"]

    # Daily counts on the occurrence clock, 2020-2023, every date present.
    all_days = pd.date_range("2020-01-01", "2023-12-31", freq="D")
    daily = core.groupby("date_occ").size().reindex(all_days, fill_value=0)
    day, month = daily.index.day, daily.index.month
    mid = (day >= 2) & (day <= 28)
    mean1, mean_mid = daily[day == 1].mean(), daily[mid].mean()
    check(f"mean count on day 1 = {MEAN_DAY1}", close(mean1, MEAN_DAY1, 0.05)
          and close(mean1, pilot["mean_day1"], 0.01), f"{mean1:.2f} (results {pilot['mean_day1']})")
    check(f"mean count on days 2-28 = {MEAN_DAYS_2_28}", close(mean_mid, MEAN_DAYS_2_28, 0.005)
          and close(mean_mid, pilot["mean_days_2_28"], 0.01), f"{mean_mid:.2f} (results {pilot['mean_days_2_28']})")

    first_not_jan = (day == 1) & (month != 1)
    check("44 non-January 1sts and 48*27 mid days", first_not_jan.sum() == 44 and mid.sum() == 48 * 27)
    ref = day.isin(REF_DAYS)
    w1_table = {row["delay_bucket"]: row for row in results["heaping"]["delay_bucket_ratios"]}
    edges = {"0": (0, 0), "1": (1, 1), "2-7": (2, 7), "8-30": (8, 30), "31-365": (31, 365), ">365": (366, 10**6)}
    for bucket, (lo, hi) in edges.items():
        rows = core[core["delay_days"].between(lo, hi)]
        s = rows.groupby("date_occ").size().reindex(all_days, fill_value=0)
        ratio = s[first_not_jan].mean() / s[mid].mean()
        reported = pilot["day1_not_jan_ratio_by_bucket"][bucket]
        check(f"day-1 ratio vs days 2-28, delay {bucket}", round(ratio, 2) == PILOT_BUCKET_RATIOS[bucket]
              and close(ratio, reported, 0.001), f"{ratio:.3f} (pilot {PILOT_BUCKET_RATIOS[bucket]}, results {reported})")
        ratio_ref = s[first_not_jan].mean() / s[ref].mean()
        reported_ref = w1_table[bucket]["day1_not_jan"]
        check(f"day-1 ratio vs reference days, delay {bucket}", close(ratio_ref, reported_ref, 0.001),
              f"{ratio_ref:.3f} (results {reported_ref})")

    series = pd.read_csv(paths.ROOT / "workflows" / "w1_when" / "outputs" / "daily_series.csv", parse_dates=["date"])
    by_year = series.groupby(series["date"].dt.year)[["raw_total", "adjusted_total"]].sum()
    for year, n in YEAR_COUNTS.items():
        raw, adj = by_year.loc[year, "raw_total"], by_year.loc[year, "adjusted_total"]
        check(f"{year}: raw = file count, adjusted = raw", raw == n and close(adj, raw, 1e-6), f"{adj:,.6f}")

    check_gap(results)
    premise = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["premise_family"])["premise_family"].value_counts()
    check("premise family totals match A1", premise.to_dict() == PREMISE_TOTALS, str(premise.to_dict()))

    print(f"\n{len(failures)} check(s) failed" if failures else "\nall checks passed")
    return 1 if failures else 0


def check_gap(results: dict) -> None:
    """The 2024 gap by family and by division, recomputed from report dates with plain pandas."""
    df = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["date_rptd", "crime_family", "bureau", "area_name"])
    rptd = df["date_rptd"]
    window_24 = rptd.between("2024-06-01", "2024-11-30")
    window_23 = rptd.between("2023-06-01", "2023-11-30")
    ratio = df[window_24]["crime_family"].value_counts() / df[window_23]["crime_family"].value_counts()
    for family, expected in STABLE_FAMILY_RATIOS.items():
        check(f"Jun-Nov 2024/2023 reports, {family}", round(float(ratio[family]), 2) == expected,
              f"{ratio[family]:.3f} (expected {expected})")

    df = df[rptd.dt.year.isin([2023, 2024])]
    keys = ["bureau", "area_name", df["date_rptd"].dt.year.rename("year"), df["date_rptd"].dt.month.rename("month")]
    counts = df.groupby(keys).size().unstack("year")
    by_month = (counts[2024] / counts[2023]).rename("ratio").reset_index()
    check_division_weeks(df, results)
    saved = pd.read_csv(paths.ROOT / "workflows" / "w1_when" / "outputs" / "division_month_ratio.csv")
    merged = saved.merge(by_month, left_on=["division", "month"], right_on=["area_name", "month"])
    check("division_month_ratio.csv matches", len(merged) == len(by_month)
          and bool(((merged["ratio_x"] - merged["ratio_y"]).abs() < 1e-9).all()))
    check("rollout_by_bureau has a first break per bureau",
          all(v["first_break"] for v in results["rollout_by_bureau"].values()))


def check_division_weeks(df: pd.DataFrame, results: dict) -> None:
    """Each division's first sustained week below 0.75 (that week and the next two), with week
    index (day of year - 1) // 7 on the report date, must be the week that contains its bureau's
    model break or the week after."""
    week = (df["date_rptd"].dt.day_of_year - 1) // 7
    counts = df.groupby(["bureau", "area_name", df["date_rptd"].dt.year, week]).size()
    rows, offsets, exceptions = {}, {}, []
    for (bureau, division), c in counts.groupby(level=[0, 1]):
        c = c.droplevel([0, 1]).unstack(0, fill_value=0)
        below = list(c[2024] / c[2023] < 0.75)
        weeks = list(c.index)
        first = next((weeks[i] for i in range(len(weeks) - 2) if all(below[i:i + 3])), None)
        if first is None:
            exceptions.append(f"{division} ({bureau}): no sustained week")
            continue
        brk = pd.Timestamp(results["rollout_by_bureau"][bureau]["first_break"])
        offset = first - (brk.day_of_year - 1) // 7
        offsets.setdefault(bureau, set()).add(offset)
        rows[division] = (bureau, offset, str(pd.Timestamp("2024-01-01") + pd.Timedelta(weeks=first))[:10])
        if offset not in (0, 1):
            exceptions.append(f"{division} ({bureau}): {offset:+d} weeks")
    detail = "; ".join(f"{b} {sorted(o)}" for b, o in sorted(offsets.items()))
    check("each division's first sustained week below 0.75 is its bureau's break week or the next",
          not exceptions, ("; ".join(exceptions) + " | " if exceptions else "") + f"offsets in weeks: {detail}")
    saved = {d: (v["bureau"], v["weeks_after_bureau_break"], v["first_sustained_week_start"])
             for d, v in results.get("rollout_by_division", {}).items()}
    check("rollout_by_division matches", saved == rows, f"{len(rows)} divisions")


if __name__ == "__main__":
    sys.exit(main())
