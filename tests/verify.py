"""End-to-end checks against the real data. Run after run_all.py: python tests/verify.py

Headline numbers are recomputed here with plain pandas straight from the incident parquet,
not through the workflow functions, and compared with each workflow's outputs/results.json.
Exits non-zero if any check fails.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared import paths  # noqa: E402

RESULTS = paths.ROOT / "workflows" / "w1_when" / "outputs" / "results.json"
W2_RESULTS = paths.ROOT / "workflows" / "w2_where" / "outputs" / "results.json"
POLYGONS = paths.REFERENCE_DIR / "reporting_districts.geojson"
W3_RESULTS = paths.ROOT / "workflows" / "w3_what" / "outputs" / "results.json"
# Rows read by eye from MO_CODES_Numerical_20191119.pdf (rev. 07/19).
MO_SPOT_CHECK = {"0100": "Suspect Impersonate", "0344": "Removes vict property", "0922": "ATM Theft with PIN number",
                 "1822": "Stranger", "2004": "Suspect is homeless/transient"}
# W2 pilot (16 Nov), DBSCAN with 100 records per core point: radius, clusters, share of clusters
# with 1-3 coordinates, largest cluster's share of all records.
PILOT_DBSCAN = [(50, 1_400, 0.72, 0.002), (100, 1_746, 0.263, 0.028), (200, 540, 0.044, 0.511)]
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
    check_w2()
    check_w3()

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


def check_w2() -> None:
    """W2: recomputed from the parquet and the polygon file with plain pandas, compared with W2's results."""
    w2 = json.loads(W2_RESULTS.read_text())
    out = W2_RESULTS.parent
    df = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["lat", "lon", "rd", "location", "crime_family", "in_core"])
    core = df[df["in_core"]]
    located = core.dropna(subset=["lat", "lon"])
    per_point = located.groupby(["lat", "lon"]).size().sort_values(ascending=False)
    top = located.set_index(["lat", "lon"]).loc[per_point.index[0], "location"].mode().iat[0]
    check("W2: located records and distinct coordinates", (len(located), len(per_point)) == (875_087, 76_404),
          f"{len(located):,} on {len(per_point):,}")
    check("W2: 1,054 coordinates hold 100+ records", int((per_point >= 100).sum()) == 1_054)
    check("W2: largest stack is 1,443 records at 800 N Alameda St", (per_point.iat[0], top) == (1_443, "800 N ALAMEDA ST"))

    features = json.loads(POLYGONS.read_text())["features"]
    codes = {f"{f['properties']['REPDIST']:04d}" for f in features}
    by_rd = core.groupby("rd").size()
    missing = by_rd[~by_rd.index.isin(codes)]
    check("W2: 1,135 polygons; 72 codes without one hold 1,994 records",
          (len(features), len(missing), int(missing.sum())) == (1_135, 72, 1_994),
          f"{len(features)}, {len(missing)}, {int(missing.sum())}")
    check("W2: same in results.json", (w2["data"]["codes_without_polygon"], w2["data"]["records_without_polygon"])
          == (len(missing), int(missing.sum())))

    kept = by_rd[by_rd >= 300]
    share = kept.sum() / by_rd.sum()
    check("W2: 938 districts with 300+ records hold 96.3%", len(kept) == 938 and close(share, 0.963, 0.0005),
          f"{len(kept)}, {share:.4f}")
    counts = pd.crosstab(core["rd"], core["crime_family"].astype(str)).loc[kept.index].to_numpy() + 0.5
    logs = np.log(counts)
    clr = logs - logs.mean(axis=1, keepdims=True)
    sv = np.linalg.svd(clr - clr.mean(axis=0), compute_uv=False)
    pc1 = sv[0] ** 2 / (sv ** 2).sum()
    check("W2: PC1 of the district clr explains 40.5% (numpy SVD)",
          close(pc1, w2["iteration2"]["pca_explained"]["PC1"], 0.001) and close(pc1, 0.405, 0.001), f"{pc1:.4f}")
    grid = {(g["radius_m"], g["min_records"]): g for g in w2["iteration1"]["dbscan_grid"]}
    for radius, n, small, largest in PILOT_DBSCAN:
        g = grid[(radius, 100)]
        check(f"W2: DBSCAN {radius} m reproduces the pilot", g["clusters"] == n and close(g["share_small"], small, 0.005)
              and close(g["largest_share"], largest, 0.005), f"{g['clusters']}, {g['share_small']:.3f}, {g['largest_share']:.3f}")

    # Same-type share among the six nearest districts, recomputed with scipy instead of scikit-learn.
    scores = pd.read_csv(out / "district_scores.csv", dtype={"rd": str})
    centres = pd.read_csv(out / "district_table.csv", dtype={"rd": str}).set_index("rd").loc[scores["rd"], ["cx", "cy"]]
    _, idx = cKDTree(centres.to_numpy()).query(centres.to_numpy(), k=7)
    types = scores["type"].to_numpy()
    same = float((types[idx[:, 1:]] == types[:, None]).mean())
    jc = w2["iteration2"]["join_count"]
    check("W2: same-type share among 6 nearest districts matches", close(same, jc["observed"], 1e-4),
          f"{same:.4f} vs chance {jc['perm_mean']:.3f}")
    nmi = w2["iteration2"]["nmi"]
    check("W2: volume removed (NMI with volume: counts > 0.4, mix < 0.1)",
          nmi["nmi_counts_volume"] > 0.4 and nmi["nmi_mix_volume"] < 0.1, str(nmi))


def check_w3() -> None:
    """W3: blank rates and code statistics recounted with plain Python, compared with W3's results."""
    w3 = json.loads(W3_RESULTS.read_text())
    df = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["mocodes", "crime_family", "weapon_cd", "in_core", "date_occ"])
    core = df[df["in_core"]]
    fam = core["crime_family"].astype(str)
    blank = core["mocodes"].isna()
    vt = fam == "Vehicle theft"
    check("W3: 95.4% of vehicle thefts have no MO codes; 77.7% of no-MO records are vehicle theft",
          close(blank[vt].mean(), 0.954, 0.0005) and close(vt[blank].mean(), 0.777, 0.0005),
          f"{blank[vt].mean():.4f}, {vt[blank].mean():.4f}")
    weapon = core["weapon_cd"].notna().groupby(fam).mean()
    check("W3: weapon field filled for 99.9% of simple assaults and of aggravated, 0.3% of vehicle thefts",
          close(weapon["Simple assault"], 0.999, 0.0005) and weapon["Aggravated assault, robbery & homicide"] >= 0.999
          and close(weapon["Vehicle theft"], 0.003, 0.0005), str(weapon.round(4).to_dict()))

    per_code, per_pair = Counter(), Counter()
    for codes, family in zip(core["mocodes"].dropna(), fam[~blank]):
        for code in set(codes.split()):
            per_code[code] += 1
            per_pair[code, family] += 1
    coded = int((~blank).sum())
    studied = {c for c, n in per_code.items() if n >= 500}
    purity = {c: max(per_pair[c, f] for f in set(fam)) / per_code[c] for c in studied}
    definitional = {c for c in studied if purity[c] >= 0.9}
    generic = {c for c in studied if per_code[c] / coded > 0.2}
    cl = w3["cleaning"]
    check("W3: 215 studied codes, 46 definitional, 2 generic, 167 kept",
          (len(studied), len(definitional), len(generic), len(studied - definitional - generic)) == (215, 46, 2, 167))
    check("W3: removed and kept codes match results.json", definitional == set(cl["definitional"])
          and generic == set(cl["generic"]) and studied - definitional - generic == set(cl["kept"]))
    # The leak stated as a limit: purity uses the 2023 test labels too. On 2020-2022 alone the same 46
    # of the 215 codes reach 0.9; only the 500-record cut shrinks with three years (195 studied, 41 of the 46).
    train = core["date_occ"].dt.year <= 2022
    tr_code, tr_pair = Counter(), Counter()
    for codes, family in zip(core.loc[train, "mocodes"].dropna(), fam[train & ~blank]):
        for code in set(codes.split()):
            tr_code[code] += 1
            tr_pair[code, family] += 1
    tr_purity = {c: max(tr_pair[c, f] for f in set(fam)) / tr_code[c] for c in studied}
    tr_studied = {c for c, n in tr_code.items() if n >= 500}
    check("W3: purity on 2020-2022 picks the same 46 codes; the 500-record cut on 2020-2022 keeps 195 (41 of the 46)",
          {c for c in studied if tr_purity[c] >= 0.9} == definitional
          and (len(tr_studied), len(tr_studied & definitional)) == (195, 41),
          f"{len(tr_studied)} studied, {len(tr_studied & definitional)} definitional")
    lookup = pd.read_csv(paths.REFERENCE_DIR / "mo_codes.csv", dtype=str).set_index("code")["description"]
    check("W3: MO lookup has 824 codes; spot rows match the PDF", len(lookup) == 824 and all(
          lookup[c] == d for c, d in MO_SPOT_CHECK.items()), f"{len(lookup)} codes")
    share = {c: per_pair[c, "Identity theft & fraud"] / per_code[c] for c in ("0922", "0928")}
    check("W3: 0922 and 0928 are over 99.5% identity theft", all(v > 0.995 for v in share.values()),
          str({c: round(v, 4) for c, v in share.items()}))

    # Records with no cleaned code left: all 2023 coded records outside vehicle theft (M2 used a sample of them).
    kept = set(cl["kept"])
    m2 = core[~blank & ~vt & (core["date_occ"].dt.year == 2023)]
    empty = m2["mocodes"].map(lambda s: not (set(s.split()) & kept))
    fam23 = fam.loc[empty.index]
    e = w3["m2"]["empty_after_cleaning"]
    check("W3: about 19% of 2023 M2 records keep no code; 69% of identity theft",
          close(empty.mean(), e["share"], 0.01)
          and close(empty[fam23 == "Identity theft & fraud"].mean(), e["by_family"]["Identity theft & fraud"], 0.02),
          f"{empty.mean():.4f} against sample {e['share']}")

    # Link to W1: identity theft filed within a day, inside W1's peak window, days 1-3 against days 4-28.
    idt = w3["idtheft"]
    delay = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=["delay_days"])["delay_days"].loc[core.index]
    day = core["date_occ"].dt.day
    base = (fam == "Identity theft & fraud") & (delay <= 1) & core["date_occ"].between(*idt["window"])
    g13, g428 = base & day.between(1, 3), base & day.between(4, 28)
    check("W3: link to W1 has 5,918 records dated days 1-3 and 4,962 dated days 4-28",
          (int(g13.sum()), int(g428.sum())) == (5918, 4962) == (idt["days_1_3"]["records"], idt["days_4_28"]["records"]),
          f"{int(g13.sum())}, {int(g428.sum())}")
    share = {c: tuple(round(core.loc[g & ~blank, "mocodes"].str.split().map(lambda s, c=c: c in s).mean(), 4)
                      for g in (g13, g428)) for c in ("0922", "0100")}
    check("W3: link codes 0922 (0.4345 / 0.1503) and 0100 (0.5059 / 0.2917)",
          share == {"0922": (0.4345, 0.1503), "0100": (0.5059, 0.2917)}, str(share))


if __name__ == "__main__":
    sys.exit(main())
