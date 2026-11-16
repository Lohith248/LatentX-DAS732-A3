"""T1 for W1: aggregate the incident table into daily counts on two clocks.

Occurrence clock: when the crime happened (date_occ), split by how late it was reported.
Report clock: when the report was filed (date_rptd).
"""
from collections.abc import Iterable

import pandas as pd

DELAY_BUCKETS = ["0", "1", "2-7", "8-30", "31-365", ">365"]
# Upper delay (days) of each bucket, so a reliability cut-off can be matched to bucket edges.
BUCKET_UPPER = {"0": 0, "1": 1, "2-7": 7, "8-30": 30, "31-365": 365, ">365": float("inf")}

SERIES_START = "2020-01-01"
SERIES_END = "2024-12-31"


def delay_bucket(delay_days: pd.Series) -> pd.Series:
    """Label each delay with its bucket; bins are right-closed: 0 | 1 | 2-7 | 8-30 | 31-365 | >365."""
    edges = [-1, 0, 1, 7, 30, 365, float("inf")]
    return pd.cut(delay_days, bins=edges, labels=DELAY_BUCKETS)


def buckets_up_to(max_delay_days: int) -> list[str]:
    """Buckets whose delays are all <= max_delay_days; the cut-off must sit on a bucket edge."""
    if max_delay_days not in (1, 7, 30):
        raise ValueError("reliable_delay_days must be 1, 7 or 30 to align with a bucket edge")
    return [b for b in DELAY_BUCKETS if BUCKET_UPPER[b] <= max_delay_days]


def daily_counts(incidents: pd.DataFrame) -> pd.DataFrame:
    """Occurrence date x crime_family x delay_bucket counts, zero-filled on the complete grid."""
    df = incidents.loc[incidents["date_occ"].between(SERIES_START, SERIES_END)]
    counts = (df.assign(delay_bucket=delay_bucket(df["delay_days"]))
                .groupby(["date_occ", "crime_family", "delay_bucket"], observed=True)
                .size())
    grid = pd.MultiIndex.from_product(
        [pd.date_range(SERIES_START, SERIES_END, freq="D"),
         sorted(df["crime_family"].unique()),
         pd.CategoricalIndex(DELAY_BUCKETS, categories=DELAY_BUCKETS, ordered=True)],
        names=["date_occ", "crime_family", "delay_bucket"])
    out = counts.reindex(grid, fill_value=0).rename("count").reset_index()
    out["crime_family"] = out["crime_family"].astype("string")
    out["delay_bucket"] = pd.Categorical(out["delay_bucket"], categories=DELAY_BUCKETS, ordered=True)
    out["count"] = out["count"].astype("int32")
    return out


def report_daily(incidents: pd.DataFrame) -> pd.DataFrame:
    """Report date x crime_family x bureau counts over every report date in the file, zero-filled."""
    keys = ["date_rptd", "crime_family", "bureau"]
    counts = incidents.groupby(keys).size()
    grid = pd.MultiIndex.from_product(
        [pd.date_range(incidents["date_rptd"].min(), incidents["date_rptd"].max(), freq="D"),
         sorted(incidents["crime_family"].unique()), sorted(incidents["bureau"].unique())], names=keys)
    out = counts.reindex(grid, fill_value=0).rename("count").reset_index()
    out["crime_family"] = out["crime_family"].astype("string")
    out["bureau"] = out["bureau"].astype("string")
    out["count"] = out["count"].astype("int32")
    return out


def division_month_ratio(incidents: pd.DataFrame) -> pd.DataFrame:
    """Model-free check: each division's 2024 monthly report count over the same month of 2023."""
    rptd = incidents["date_rptd"]
    df = incidents.loc[rptd.dt.year.isin([2023, 2024])]
    counts = (df.groupby(["bureau", "area_name", df["date_rptd"].dt.year.rename("year"),
                          df["date_rptd"].dt.month.rename("month")]).size().unstack("year"))
    out = (counts[2024] / counts[2023]).rename("ratio").reset_index()
    out["count_2023"], out["count_2024"] = counts[2023].to_numpy(), counts[2024].to_numpy()
    out = out.rename(columns={"area_name": "division"})
    out["division"] = out["division"].astype("string")
    out["bureau"] = out["bureau"].astype("string")
    return out


SWITCH_RATIO = 0.75   # a week counts as switched when 2024 has under 75% of the 2023 reports
SUSTAINED_WEEKS = 3   # that week and the next two


def division_week_rollout(incidents: pd.DataFrame) -> pd.DataFrame:
    """Model-free switch date per division: its first sustained week below SWITCH_RATIO.

    Week index = (day of year - 1) // 7 on the report date, so week 0 is 1-7 Jan in both years.
    Ratio = 2024 report count / 2023 report count in the same week index and division.
    The first sustained week is the first week whose ratio is below 0.75 and whose next two
    weeks are also below 0.75. After 29 Feb the 2024 week is shifted one calendar day against
    2023 (2024 is a leap year), which does not matter at weekly resolution.
    Returns bureau, division, first_week and the 2024 start date of that week.
    """
    df = incidents.loc[incidents["date_rptd"].dt.year.isin([2023, 2024])]
    week = ((df["date_rptd"].dt.dayofyear - 1) // 7).rename("week")
    counts = (df.groupby(["bureau", "area_name", df["date_rptd"].dt.year.rename("year"), week])
                .size().unstack("year", fill_value=0))
    below = (counts[2024] / counts[2023] < SWITCH_RATIO).groupby(level=["bureau", "area_name"])
    sustained = below.transform(lambda s: s.rolling(SUSTAINED_WEEKS).sum().shift(1 - SUSTAINED_WEEKS)
                                == SUSTAINED_WEEKS)
    first = sustained[sustained].reset_index("week")["week"].groupby(level=["bureau", "area_name"]).min()
    out = first.rename("first_week").reset_index().rename(columns={"area_name": "division"})
    out["week_start"] = pd.Timestamp("2024-01-01") + pd.to_timedelta(out["first_week"] * 7, unit="D")
    return out


def to_series(counts: pd.DataFrame, families: Iterable[str] | str | None = None,
              buckets: Iterable[str] | None = None, date_col: str = "date_occ",
              bureau: str | None = None) -> pd.Series:
    """Daily total for the chosen families, delay buckets and bureau (None means all), complete index."""
    rows = counts
    if bureau is not None:
        rows = rows.loc[rows["bureau"] == bureau]
    if families is not None:
        families = [families] if isinstance(families, str) else list(families)
        rows = rows.loc[rows["crime_family"].isin(families)]
    if buckets is not None:
        rows = rows.loc[rows["delay_bucket"].isin(list(buckets))]
    series = rows.groupby(date_col)["count"].sum()
    full = pd.date_range(counts[date_col].min(), counts[date_col].max(), freq="D")
    return series.reindex(full, fill_value=0).astype(float).rename("count")
