"""Read W1's small committed outputs. Used by the figure export and by the app, which must run
without data/processed/ and never refit a model."""
import json

import pandas as pd

from shared import paths

OUT = paths.ROOT / "workflows" / "w1_when" / "outputs"


def results() -> dict:
    return json.loads((OUT / "results.json").read_text())


def prepare_stats() -> dict:
    return json.loads(paths.PREPARE_STATS_JSON.read_text())


def daily_counts() -> pd.DataFrame:
    return pd.read_parquet(OUT / "daily_counts.parquet")


def daily_series() -> pd.DataFrame:
    """Date-indexed raw, adjusted and naive totals, 2020-2024."""
    return pd.read_csv(OUT / "daily_series.csv", parse_dates=["date"]).set_index("date").asfreq("D")


def family_series(family: str) -> pd.Series:
    """Raw daily series of one crime family."""
    df = pd.read_parquet(OUT / "daily_series_by_family.parquet")
    s = df.loc[df["crime_family"] == family].set_index("date")["raw"]
    return s.asfreq("D")


def decomposition(series: str = "raw") -> pd.DataFrame:
    df = pd.read_parquet(OUT / "decomposition.parquet")
    return df.loc[df["series"] == series].set_index("date").drop(columns="series")


def rolling_forecasts() -> pd.DataFrame:
    return pd.read_parquet(OUT / "rolling_forecasts.parquet")


def signed_error_by_day() -> pd.DataFrame:
    return pd.read_csv(OUT / "signed_error_by_day.csv").set_index("day_of_month")


def family_ratios() -> pd.DataFrame:
    return pd.read_csv(OUT / "family_ratios.csv")


def idtheft_share() -> pd.DataFrame:
    return pd.read_csv(OUT / "idtheft_monthly_share.csv", parse_dates=["month"])


def counterfactual_occurrence() -> pd.DataFrame:
    return pd.read_parquet(OUT / "counterfactual_occurrence.parquet").set_index("date")


def counterfactual_report() -> pd.DataFrame:
    return pd.read_parquet(OUT / "counterfactual_report.parquet").set_index("date")


def metrics() -> pd.DataFrame:
    return pd.read_csv(OUT / "metrics.csv")


def division_month_ratio() -> pd.DataFrame:
    return pd.read_csv(OUT / "division_month_ratio.csv")


def report_clock_groups() -> pd.DataFrame:
    return pd.read_parquet(OUT / "report_clock_groups.parquet")
