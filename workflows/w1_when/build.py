"""Run the whole W1 "When" compute pipeline and write its outputs.

Reads data/processed/incidents.parquet (built by shared.prepare) and writes tables and
results.json to workflows/w1_when/outputs/. Run: python -m workflows.w1_when.build
"""
import json
import time

import numpy as np
import pandas as pd

from shared import paths, style  # noqa: F401  (style sets the plot template on import)
from shared.workflow_diagram import save as save_diagram, team_figure
from workflows.w1_when import changepoint, data, figures, forecast, heaping, tables

OUT = data.OUT
FIGURES = paths.ROOT / "workflows" / "w1_when" / "figures"
CORE = slice(paths.CORE_START, paths.CORE_END)
COLUMNS = ["date_occ", "date_rptd", "delay_days", "crime_family", "bureau", "area_name"]


def rounded(value, digits: int = 4):
    """Round floats only when writing JSON; dates become ISO strings."""
    if isinstance(value, dict):
        return {str(k): rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, (float, np.floating)):
        return round(float(value), digits)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    return value


def records(df: pd.DataFrame) -> list[dict]:
    return df.to_dict(orient="records")


def pilot_check(counts: pd.DataFrame) -> dict:
    """The pilot's own definitions (days 2-28 as reference), kept so verify.py can compare them."""
    total = tables.to_series(counts)[CORE]
    d, m = total.index.day, total.index.month
    mid = (d >= 2) & (d <= 28)
    out = {"mean_day1": float(total[d == 1].mean()), "mean_days_2_28": float(total[mid].mean()),
           "day1_not_jan_ratio_by_bucket": {}}
    for bucket in tables.DELAY_BUCKETS:
        s = tables.to_series(counts, buckets=[bucket])[CORE]
        out["day1_not_jan_ratio_by_bucket"][bucket] = float(s[(d == 1) & (m != 1)].mean() / s[mid].mean())
    return out


def heaping_section(counts, daily, ledger, raw, adjusted, naive, uniform) -> dict:
    """K1 diagnostics and how much the transformation moved."""
    core = {"raw": raw[CORE], "adjusted": adjusted[CORE], "naive": naive[CORE], "uniform": uniform[CORE]}
    core_ledger = ledger[ledger["month"] < "2024-01"]
    heap_moved = float(core_ledger["heap"].sum())
    rows_in_core = float(raw[CORE].sum())

    idr = tables.to_series(counts, heaping.IDTHEFT, tables.buckets_up_to(heaping.RELIABLE_DELAY_DAYS))[CORE]
    grid = heaping.month_grid(idr)
    total_grid = heaping.month_grid(raw[CORE])
    return {
        "heaping_index": {name: {f"day{d}": heaping.heaping_index(s, d) for d in (1, 15)}
                          for name, s in core.items()},
        "uniformity": {name: heaping.uniformity_test(s) for name, s in core.items()},
        "delay_bucket_ratios": records(heaping.delay_bucket_table(counts)),
        "idtheft_delay_le1_by_year": records(heaping.idtheft_by_year(counts)),
        "heap_moved_core": {
            "month_heap_day1": float(core_ledger.query("heap_day == 1").eval("heap - year_heap").sum()),
            "year_heap_jan1": float(core_ledger["year_heap"].sum()),
            "month_heap_day15": float(core_ledger.query("heap_day == 15")["heap"].sum()),
            "total": heap_moved, "share_of_core_records": heap_moved / rows_in_core},
        # 1 Jan cases where the year heap hit its cap (the whole 1 Jan heap); expected to be rare.
        "year_heap_capped_cases": int(((core_ledger["year_heap"] > 0)
                                       & (core_ledger["year_heap"] >= core_ledger["heap"])).sum()),
        "start_of_month_factor_s_day1": start_factor_summary(daily, 1),
        "naive_vs_ours": {
            "naive_net_moved_from_day1_total_core": float((total_grid[1] - total_grid[heaping.REF_DAYS].mean(axis=1)).sum()),
            "idtheft_reliable_day1_excess_naive_would_move": float((grid[1] - grid[heaping.REF_DAYS].mean(axis=1)).sum()),
            "idtheft_reliable_day1_moved_by_ours": 0.0,
            "idtheft_reliable_day1_records": float(grid[1].sum())},
    }


def start_factor_summary(daily: pd.DataFrame, day: int) -> dict:
    """Range of the start-of-month factor s[f, year] over families and years, as a sanity check."""
    factors = []
    for family, rows in daily.groupby("crime_family"):
        rec = rows.set_index("date")["recalled"]
        grid = heaping.month_grid(rec)
        controls = heaping.HEAP_DAYS[day]
        s = heaping.ratio_by_year(grid[list(controls)].mean(axis=1), grid[heaping.REF_DAYS].mean(axis=1))
        factors.append(s.groupby(s.index.year).first().rename(family))
    table = pd.concat(factors, axis=1)
    return {"min": float(table.min().min()), "median": float(np.nanmedian(table.to_numpy())),
            "max": float(table.max().max()),
            "by_family_year": {fam: {str(y): float(v) for y, v in col.items()} for fam, col in table.items()}}


def forecast_section(raw, adjusted, adjusted_drop, naive) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Choose the spec once, then evaluate all six variants on the same 2023 folds."""
    selection = raw["2020-01-01":"2022-12-31"]
    spec, grid = forecast.choose_spec(selection)
    variants = [("a_snaive_raw", raw, "snaive", False), ("b_dhr_raw", raw, "dhr", False),
                ("c_dhr_raw_day1_dummies", raw, "dhr", True), ("d_dhr_adjusted", adjusted, "dhr", False),
                ("e_dhr_adjusted_drop", adjusted_drop, "dhr", False), ("f_dhr_naive", naive, "dhr", False)]
    all_records, table, by_day = [], [], {}
    for name, target, model, dummies in variants:
        recs = forecast.rolling_forecasts(name, target, model, spec, dummies)
        if model == "snaive":
            residuals = target[CORE].diff(7).dropna().to_numpy()
        else:
            residuals = forecast.in_sample_residuals(forecast.fit_dhr(target[CORE], spec, dummies))
        table.append({"variant": name, **forecast.metrics(recs, raw),
                      "ljung_box_p_lag14": forecast.ljung_box_p(residuals)})
        by_day[name] = forecast.signed_error_by_day(recs)
        all_records.append(recs)
    metric = {row["variant"]: row["mae_ref_days_vs_raw"] for row in table}
    section = {
        "spec": spec, "spec_grid": records(grid), "kpss_log_raw_2020_2022": forecast.kpss_level(selection),
        "metrics": table,
        "fair_comparison": {
            "metric": "MAE of the median forecast against the RAW series on reference days (4-28 without 15)",
            "m1_raw_vs_drop": {"b_dhr_raw": metric["b_dhr_raw"], "e_dhr_adjusted_drop": metric["e_dhr_adjusted_drop"],
                               "note": "the drop variant's own target equals raw on these days, so this pair "
                                       "shares training targets there as well as test targets"},
            "all_variants": metric}}
    return section, pd.concat(all_records, ignore_index=True), pd.DataFrame(by_day).rename_axis("day_of_month")


def changepoint_summary(fit: dict) -> dict:
    """Break dates and the level of each segment on the ratio scale (exp of the log mean)."""
    return {"break_dates": fit["break_dates"],
            "segments": [{"start": s["start"], "end": s["end"], "level": float(np.exp(s["mean"]))}
                         for s in fit["segments"]],
            "bic": records(fit["bic"])}


def gap_section(report: pd.DataFrame, spec: dict, last_day: pd.Timestamp) -> tuple[dict, pd.DataFrame]:
    """Where and what the 2024 gap is, on the report clock: per bureau and per crime family."""
    groups = [("bureau", b, {"bureau": b}) for b in sorted(report["bureau"].unique())]
    groups += [("crime_family", f, {"families": f}) for f in sorted(report["crime_family"].unique())]
    rollout, coverage, daily = {}, {}, []
    for kind, name, selection in groups:
        fit = forecast.report_clock(tables.to_series(report, date_col="date_rptd", **selection), spec)
        daily.append(fit["daily"][["expected", "actual", "ratio"]].assign(group_type=kind, group=name))
        if kind == "bureau":
            ratio = fit["daily"]["ratio"][:last_day]
            assert (ratio > 0).all(), f"{name} has a 2024 report day with no records; log ratio undefined"
            seg = changepoint_summary(changepoint.segment_series(np.log(ratio)))
            levels = seg["segments"]
            rollout[name] = {"first_break": seg["break_dates"][0] if seg["break_dates"] else None,
                             "level_before": levels[0]["level"],
                             "level_after": levels[1]["level"] if len(levels) > 1 else None, **seg}
        else:
            coverage[name] = fit["stable_coverage"]
    table = pd.concat(daily).rename_axis("date").reset_index()
    return {"rollout_by_bureau": rollout, "coverage_by_family": coverage}, table


def division_rollout(incidents: pd.DataFrame, rollout: dict) -> dict:
    """Each division's first sustained week below 0.75 (tables.division_week_rollout), in weeks
    after the week that contains its bureau's first model break."""
    bureau_week = {b: (pd.Timestamp(v["first_break"]).day_of_year - 1) // 7 for b, v in rollout.items()}
    weeks = tables.division_week_rollout(incidents)
    return {row.division: {"bureau": row.bureau, "first_sustained_week_start": row.week_start,
                           "weeks_after_bureau_break": int(row.first_week - bureau_week[row.bureau])}
            for row in weeks.itertuples()}


def main() -> None:
    start = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    incidents = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=COLUMNS)

    counts = tables.daily_counts(incidents)
    report = tables.report_daily(incidents)
    counts.to_parquet(OUT / "daily_counts.parquet", index=False)
    report.to_parquet(OUT / "report_daily.parquet", index=False)

    daily, ledger = heaping.deheap(counts)
    raw, adjusted = heaping.total(daily, "raw"), heaping.total(daily, "adjusted")
    adjusted_drop = heaping.total(heaping.deheap(counts, method="drop")[0], "adjusted")
    uniform = heaping.total(heaping.deheap(counts, method="uniform")[0], "adjusted")
    naive = heaping.naive_flatten(raw)
    ledger.to_csv(OUT / "heap_ledger.csv", index=False)
    pd.DataFrame({"date": raw.index, "raw_total": raw.to_numpy(), "adjusted_total": adjusted.to_numpy(),
                  "naive_total": naive.to_numpy()}).to_csv(OUT / "daily_series.csv", index=False)
    daily[["date", "crime_family", "raw", "adjusted"]].to_parquet(OUT / "daily_series_by_family.parquet", index=False)
    heaping.family_table(counts).to_csv(OUT / "family_ratios.csv", index=False)
    idtheft_share = heaping.idtheft_monthly_share(counts)
    idtheft_share.to_csv(OUT / "idtheft_monthly_share.csv", index=False)

    results = {"pilot_check": pilot_check(counts),
               "annual_totals": {"raw": raw.groupby(raw.index.year).sum().to_dict(),
                                 "adjusted": adjusted.groupby(adjusted.index.year).sum().to_dict()}}
    results["heaping"] = heaping_section(counts, daily, ledger, raw, adjusted, naive, uniform)
    # How much the retrospective adjustment touches the 2023 inputs of the rolling test: records
    # moved = half the absolute difference (each moved record leaves one day and lands on another).
    moved_2023 = float((adjusted["2023"] - raw["2023"]).abs().sum() / 2)
    results["heaping"]["records_moved_share_2023"] = moved_2023 / float(raw["2023"].sum())
    t_heap = time.time()

    section, rolling, by_day = forecast_section(raw, adjusted, adjusted_drop, naive)
    results["forecast"] = section
    rolling.to_parquet(OUT / "rolling_forecasts.parquet", index=False)
    pd.DataFrame(section["metrics"]).to_csv(OUT / "metrics.csv", index=False)
    by_day.to_csv(OUT / "signed_error_by_day.csv")
    decomposition = pd.concat([forecast.decompose(raw[CORE]).assign(series="raw"),
                               forecast.decompose(adjusted[CORE]).assign(series="adjusted")])
    decomposition.rename_axis("date").reset_index().to_parquet(OUT / "decomposition.parquet", index=False)
    t_forecast = time.time()

    spec = section["spec"]
    reliable_total = heaping.total(daily, "reliable")
    occ = forecast.occurrence_counterfactual(adjusted, reliable_total, incidents, spec)
    rep = forecast.report_clock(tables.to_series(report, date_col="date_rptd"), spec)
    occ["daily"].rename_axis("date").reset_index().to_parquet(OUT / "counterfactual_occurrence.parquet", index=False)
    occ["monthly"].rename_axis("month").reset_index().to_csv(OUT / "counterfactual_monthly.csv", index=False)
    rep["daily"].rename_axis("date").reset_index().to_parquet(OUT / "counterfactual_report.parquet", index=False)
    monthly = occ["monthly"].rename_axis("month").reset_index()
    results["counterfactual_2024"] = {
        "occurrence_clock": {"calibration": occ["calibration"], "actual_total": occ["actual_total"],
                             "scenario_names": {"a": "model forecast",
                                                "b": "forecast calibrated on the weeks before the transition"},
                             "scenarios": occ["totals"], "simulated_annual_mean_a": occ["simulated_annual_mean_a"],
                             "expected_values": "lognormal means exp(mu + se^2 / 2), summed",
                             "band_method": "2,000 simulated paths of the fitted model (seeded), parameters fixed",
                             "monthly": records(monthly)},
        "report_clock": {"expected_total": rep["expected_total"], "actual_total": rep["actual_total"],
                         "stable_window": [forecast.STABLE_START, forecast.STABLE_END],
                         "stable_coverage_total": rep["stable_coverage"]},
    }

    # The extract ends on the last occurrence date with records (31 Dec 2024 has none), so the
    # log ratios stop there on both clocks instead of taking log(0).
    last_day = raw[raw > 0].index.max()
    occ_ratio = np.log(occ["daily"]["actual"][:last_day] / occ["daily"]["expected_b"][:last_day])
    rep_ratio = np.log(rep["daily"]["ratio"][:last_day])
    share = idtheft_share.set_index("month")["share"][CORE]  # fitted on 2020-2023 like every model
    cp = {"window_end": last_day,
          "occurrence_clock": changepoint_summary(changepoint.segment_series(occ_ratio)),
          "report_clock": changepoint_summary(changepoint.segment_series(rep_ratio)),
          "idtheft_days_1_3_share": changepoint.segment_series(share, min_size=3)}
    cp["idtheft_days_1_3_share"]["bic"] = records(cp["idtheft_days_1_3_share"]["bic"])
    results["changepoints"] = cp
    gap, group_daily = gap_section(report, spec, last_day)
    results.update(gap)
    results["rollout_by_division"] = division_rollout(incidents, gap["rollout_by_bureau"])
    group_daily.to_parquet(OUT / "report_clock_groups.parquet", index=False)
    tables.division_month_ratio(incidents).to_csv(OUT / "division_month_ratio.csv", index=False)
    results["fit_warnings"] = dict(forecast.FIT_WARNINGS)
    (OUT / "results.json").write_text(json.dumps(rounded(results), indent=2) + "\n")
    print_summary(results)
    export_figures()
    print(f"W1 build finished in {time.time() - start:.0f} s (tables and heaping {t_heap - start:.0f} s, "
          f"forecast evaluation {t_forecast - t_heap:.0f} s, counterfactual {time.time() - t_forecast:.0f} s)")


def export_figures() -> None:
    """PNGs from the saved outputs, through the same figure functions the app uses."""
    written = figures.export_all(FIGURES, data)
    save_diagram(team_figure(), paths.ROOT / "shared" / "figures" / "team_workflow.png")
    print(f"Exported {len(written)} W1 figures and the team workflow diagram")


def print_summary(r: dict) -> None:
    h, f, c = r["heaping"], r["forecast"], r["counterfactual_2024"]["occurrence_clock"]
    hi = h["heaping_index"]
    print("Day-1 heaping index (core):",
          ", ".join(f"{k} {v['day1']['index']:.3f} [{v['day1']['lo95']:.3f}, {v['day1']['hi95']:.3f}]"
                    for k, v in hi.items()))
    print("Uniformity effect size:", ", ".join(f"{k} {v['effect_size']:.4f}" for k, v in h["uniformity"].items()))
    print(f"Heap moved (core): {h['heap_moved_core']['total']:,.0f} records "
          f"({h['heap_moved_core']['share_of_core_records']:.2%})")
    print("Spec:", f["spec"])
    print(pd.DataFrame(f["metrics"]).set_index("variant").round(3).to_string())
    print(f"phi_reliable = {c['calibration']['phi_reliable']['phi']:.4f}, "
          f"phi_maturity = {c['calibration']['phi_maturity']['phi']:.4f}; 2024 actual {c['actual_total']:,.0f}")
    for name, s in c["scenarios"].items():
        print(f"  scenario {name.upper()}: expected {s['expected']:,.0f} "
              f"[{s['expected_lo95']:,.0f}, {s['expected_hi95']:,.0f}], missing {s['missing']:,.0f}")
    for clock in ("occurrence_clock", "report_clock"):
        print(f"Breaks on {clock}:", [str(d)[:10] for d in r["changepoints"][clock]["break_dates"]])
    for bureau, v in r["rollout_by_bureau"].items():
        print(f"  {bureau}: first break {str(v['first_break'])[:10]}, level {v['level_before']:.2f} -> {v['level_after']:.2f}")
    cov = sorted(r["coverage_by_family"].items(), key=lambda kv: kv[1]["coverage"])
    print("Stable-window coverage:", ", ".join(f"{k} {v['coverage']:.2f}" for k, v in cov))
    print("Identity-theft share breaks:", [str(d)[:10] for d in r["changepoints"]["idtheft_days_1_3_share"]["break_dates"]])


if __name__ == "__main__":
    main()
