"""Date heaping on the occurrence clock: diagnostics (K1) and the de-heaping transformation (T2).

A "reliable" record was filed within RELIABLE_DELAY_DAYS of its occurrence date, so a prompt
report corroborates the date. A "recalled" record was filed later; when the victim cannot recall
the day, the form tends to get the 1st (or the 15th) of the month. All ratios compare a day of
the month with the mean over REF_DAYS: days 4-28 without the 15th, so the reference never
contains a heap day (1st or 15th) or the days 2-3 that a start-of-month stream can raise.
"""
import numpy as np
import pandas as pd
from scipy import stats

from shared.paths import SEED
from workflows.w1_when.tables import DELAY_BUCKETS, buckets_up_to, to_series

RELIABLE_DELAY_DAYS = 7
REF_DAYS = [d for d in range(4, 29) if d != 15]
# Heap day -> control days next to it, where default dates do not fall.
HEAP_DAYS = {1: (2, 3), 15: (14, 16)}
IDTHEFT = "Identity theft & fraud"
CORE_YEARS = [2020, 2021, 2022, 2023]


# ---------- diagnostics ----------

def ref_mean(series: pd.Series) -> float:
    """Mean daily count over the reference days (4-28 without 15) of every month in the series."""
    return float(series[series.index.day.isin(REF_DAYS)].mean())


def day_of_month_profile(series: pd.Series) -> pd.Series:
    """Mean daily count per day of month (1-31), divided by the reference mean."""
    return series.groupby(series.index.day).mean() / ref_mean(series)


def ratio_on(series: pd.Series, mask: np.ndarray) -> float:
    """Mean count on the dates in `mask`, relative to the reference mean."""
    return float(series[mask].mean()) / ref_mean(series)


def heaping_index(series: pd.Series, day: int = 1, n_boot: int = 2000,
                  seed: int = SEED) -> dict:
    """Whipple-style index for one day of month with a bootstrap 95% interval.

    The bootstrap resamples whole calendar months, because days within a month share a level.
    """
    dom = series.index.day
    by_month = pd.DataFrame({"day": series.where(dom == day), "ref": series.where(dom.isin(REF_DAYS))})
    g = by_month.groupby(series.index.to_period("M"))
    parts = np.column_stack([g["day"].sum(), g["day"].count(), g["ref"].sum(), g["ref"].count()])

    def ratio(totals: np.ndarray) -> np.ndarray:
        return (totals[..., 0] / totals[..., 1]) / (totals[..., 2] / totals[..., 3])

    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(parts), size=(n_boot, len(parts)))
    boot = ratio(parts[draws].sum(axis=1))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"day": day, "index": float(ratio(parts.sum(axis=0))), "lo95": float(lo), "hi95": float(hi)}


def uniformity_test(series: pd.Series) -> dict:
    """Chi-square test that counts are spread over days of month in proportion to exposure.

    Exposure is how often each day of month occurs in the window (the 31st occurs 7 times a year).
    At n near 877k any deviation is significant, so the effect size is the number to report.
    """
    dom = series.index.day
    observed = series.groupby(dom).sum()
    exposure = pd.Series(1, index=series.index).groupby(dom).sum()
    n = float(observed.sum())
    expected = n * exposure / exposure.sum()
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    k = len(observed)
    return {"chi2": chi2, "dof": k - 1, "p_value": float(stats.chi2.sf(chi2, k - 1)),
            "n": n, "effect_size": float(np.sqrt(chi2 / (n * (k - 1))))}


def delay_bucket_table(counts: pd.DataFrame, years: list[int] = CORE_YEARS) -> pd.DataFrame:
    """Day 1, 2, 3, 15 ratios per delay bucket, with 1 January kept apart from other 1sts."""
    rows = []
    for bucket in DELAY_BUCKETS + ["all"]:
        s = to_series(counts, buckets=None if bucket == "all" else [bucket])
        s = s[s.index.year.isin(years)]
        d, m = s.index.day, s.index.month
        rows.append({"delay_bucket": bucket,
                     "day1_not_jan": ratio_on(s, (d == 1) & (m != 1)),
                     "jan1": ratio_on(s, (d == 1) & (m == 1)),
                     "day2": ratio_on(s, d == 2), "day3": ratio_on(s, d == 3),
                     "day15": ratio_on(s, d == 15)})
    return pd.DataFrame(rows)


def family_table(counts: pd.DataFrame, years: list[int] = CORE_YEARS) -> pd.DataFrame:
    """Day 1, 2, 3, 15 ratios per crime family, split reliable / recalled."""
    reliable = buckets_up_to(RELIABLE_DELAY_DAYS)
    groups = {"reliable": reliable, "recalled": [b for b in DELAY_BUCKETS if b not in reliable]}
    rows = []
    for family in sorted(counts["crime_family"].unique()):
        for label, buckets in groups.items():
            s = to_series(counts, family, buckets)
            s = s[s.index.year.isin(years)]
            profile = day_of_month_profile(s)
            rows.append({"crime_family": family, "records": label, "n": int(s.sum()),
                         **{f"day{d}": float(profile[d]) for d in (1, 2, 3, 15)}})
    return pd.DataFrame(rows)


def idtheft_by_year(counts: pd.DataFrame, years: list[int] = CORE_YEARS) -> pd.DataFrame:
    """Identity theft & fraud filed within a day: days 1-3 ratios, each year on its own reference."""
    s = to_series(counts, IDTHEFT, buckets_up_to(1))
    rows = []
    for year in years:
        profile = day_of_month_profile(s[s.index.year == year])
        rows.append({"year": year, **{f"day{d}": float(profile[d]) for d in (1, 2, 3)}})
    return pd.DataFrame(rows)


def idtheft_monthly_share(counts: pd.DataFrame) -> pd.DataFrame:
    """Monthly share of reliable identity-theft records dated on days 1-3, against 3/days-in-month."""
    s = to_series(counts, IDTHEFT, buckets_up_to(RELIABLE_DELAY_DAYS))
    month = s.index.to_period("M")
    out = pd.DataFrame({"n": s.groupby(month).sum(),
                        "n_days_1_3": s[s.index.day <= 3].groupby(month[s.index.day <= 3]).sum()})
    out["share"] = out["n_days_1_3"] / out["n"]
    out["expected_share"] = 3 / out.index.days_in_month
    out.index = out.index.to_timestamp()
    return out.rename_axis("month").reset_index()


# ---------- transformation ----------

def month_grid(c: pd.Series) -> pd.DataFrame:
    """Months x day-of-month (1-31) matrix of counts; NaN where the day does not exist."""
    return c.groupby([c.index.to_period("M"), c.index.day]).sum().unstack()


def ratio_by_year(num: pd.Series, den: pd.Series) -> pd.Series:
    """sum(num) / sum(den) within each calendar year, repeated for every month of that year."""
    year = num.index.year
    ratio = num.groupby(year).sum() / den.groupby(year).sum()
    return pd.Series(ratio.reindex(year).to_numpy(), index=num.index)


def share_within(weights: pd.Series, groups: np.ndarray) -> pd.Series:
    """Each day's share of its group's total weight; equal shares where the total weight is 0."""
    total = weights.groupby(groups).transform("sum")
    size = weights.groupby(groups).transform("size")
    return (weights / total).where(total > 0, 1 / size)


def deheap_family(c: pd.Series, method: str = "proportional") -> tuple[pd.Series, pd.DataFrame]:
    """De-heap one family's daily recalled counts (whole calendar years). Returns adjusted, ledger."""
    grid = month_grid(c)
    # ponytail: no day-of-week adjustment of ref; its 24 days average over the weekly cycle.
    ref = grid[REF_DAYS].mean(axis=1)
    is_jan = grid.index.month == 1
    base = c.astype(float).copy()  # counts with every heap removed from its heap day
    month_heap = pd.Series(0.0, index=grid.index)
    year_heap = pd.Series(0.0, index=grid.index)
    ledger = []
    for day, controls in HEAP_DAYS.items():
        observed = grid[day]
        # Legitimate level of the heap day relative to ref, read off the control days, per year.
        expected = (ref * ratio_by_year(grid[list(controls)].mean(axis=1), ref)).fillna(0.0)
        heap = (observed - expected).clip(lower=0)
        extra = pd.Series(0.0, index=grid.index)
        if day == 1:
            # Typical 1st including its usual heap (Feb-Dec); what 1 Jan has beyond that is year heap.
            h = ratio_by_year(observed.where(~is_jan, 0), ref.where(~is_jan, 0))
            extra = (observed - ref * h).clip(lower=0).where(is_jan, 0.0).fillna(0.0)
            extra = np.minimum(extra, heap)  # the year heap is part of the 1 Jan heap, never more
        month_heap += heap - extra
        year_heap += extra
        heap_dates = grid.index.to_timestamp() + pd.Timedelta(days=day - 1)
        base.loc[heap_dates] = (observed - heap).to_numpy()
        ledger.append(pd.DataFrame({"month": grid.index.astype(str), "heap_day": day,
                                    "observed": observed.to_numpy(), "expected": expected.to_numpy(),
                                    "heap": heap.to_numpy(), "year_heap": extra.to_numpy()}))
    ledger = pd.concat(ledger, ignore_index=True)
    if method == "drop":
        return base, ledger
    if method not in ("proportional", "uniform"):
        raise ValueError(f"unknown method {method!r}")

    month = c.index.to_period("M")
    weights = base if method == "proportional" else pd.Series(1.0, index=c.index)
    adjusted = base + month_heap.reindex(month).to_numpy() * share_within(weights, month)
    year = c.index.year
    weights = adjusted if method == "proportional" else pd.Series(1.0, index=c.index)
    year_total = year_heap.groupby(year_heap.index.year).sum()
    adjusted = adjusted + year_total.reindex(year).to_numpy() * share_within(weights, year)
    return adjusted, ledger


def deheap(counts: pd.DataFrame, reliable_delay_days: int = RELIABLE_DELAY_DAYS,
           method: str = "proportional") -> tuple[pd.DataFrame, pd.DataFrame]:
    """De-heap recalled counts per family; reliable counts pass through unchanged.

    Returns a long daily table (date, crime_family, reliable, recalled, recalled_adjusted, raw,
    adjusted) and the heap ledger (family, month, heap day, observed, expected, heap, year_heap).

    Known limit: the adjustment is retrospective. A year's factors use all its months, so in the
    rolling test a 2023 origin sees a factor estimated with later 2023 months. This touches the
    training inputs by under 1% and never the raw targets of the fair comparison.
    """
    reliable = buckets_up_to(reliable_delay_days)
    recalled = [b for b in DELAY_BUCKETS if b not in reliable]
    daily, ledgers = [], []
    for family in sorted(counts["crime_family"].unique()):
        rel = to_series(counts, family, reliable)
        rec = to_series(counts, family, recalled)
        rec_adj, ledger = deheap_family(rec, method)
        daily.append(pd.DataFrame({"date": rel.index, "crime_family": family,
                                   "reliable": rel.to_numpy(), "recalled": rec.to_numpy(),
                                   "recalled_adjusted": rec_adj.to_numpy()}))
        ledgers.append(ledger.assign(crime_family=family))
    daily = pd.concat(daily, ignore_index=True)
    daily["raw"] = daily["reliable"] + daily["recalled"]
    daily["adjusted"] = daily["reliable"] + daily["recalled_adjusted"]
    ledger = pd.concat(ledgers, ignore_index=True)
    ledger = ledger[["crime_family", "month", "heap_day", "observed", "expected", "heap", "year_heap"]]
    return daily, ledger


def total(daily: pd.DataFrame, column: str) -> pd.Series:
    """Sum a column of the deheap table over families into one daily series."""
    s = daily.groupby("date")[column].sum()
    s.index = pd.DatetimeIndex(s.index, freq="D")
    return s


def naive_flatten(series: pd.Series) -> pd.Series:
    """Strawman: ignore delay and family, set each 1st to its month's reference-day mean.

    The difference is spread over the month's other days in proportion to their counts.
    """
    grid = month_grid(series)
    ref = grid[REF_DAYS].mean(axis=1)
    month = series.index.to_period("M")
    is_first = series.index.day == 1
    out = series.astype(float).copy()
    out[is_first] = ref.to_numpy()
    others = out.where(~is_first, 0.0)
    excess = (grid[1] - ref).reindex(month).to_numpy()
    return out + excess * share_within(others, month).where(~is_first, 0.0)
