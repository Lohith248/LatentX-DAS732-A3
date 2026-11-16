"""Fast unit tests for W1 on synthetic data. Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workflows.w1_when import changepoint, forecast, heaping, tables  # noqa: E402

DATES = pd.date_range("2022-01-01", "2023-12-31", freq="D")


def constant_series(level: float, day_extra: dict[int, float] | None = None,
                    jan1_extra: float = 0.0) -> pd.Series:
    """A flat daily series with extra counts on chosen days of month (and on 1 January)."""
    s = pd.Series(level, index=DATES, dtype=float)
    for day, extra in (day_extra or {}).items():
        s[s.index.day == day] += extra
    s[(s.index.day == 1) & (s.index.month == 1)] += jan1_extra
    return s


def counts_table(reliable: pd.Series, recalled: pd.Series) -> pd.DataFrame:
    """A daily_counts-shaped table: one family, reliable in bucket '0', recalled in '31-365'."""
    rows = []
    for bucket in tables.DELAY_BUCKETS:
        values = reliable if bucket == "0" else recalled if bucket == "31-365" else reliable * 0
        rows.append(pd.DataFrame({"date_occ": DATES, "crime_family": "Fam", "delay_bucket": bucket,
                                  "count": values.to_numpy()}))
    return pd.concat(rows, ignore_index=True)


class DeheapTests(unittest.TestCase):
    def test_yearly_totals_conserved_with_year_heap(self):
        rng = np.random.default_rng(1)
        recalled = constant_series(5, {1: 30, 15: 8}, jan1_extra=200) + rng.poisson(3, len(DATES))
        adjusted, ledger = heaping.deheap_family(recalled)
        self.assertGreater(ledger["year_heap"].sum(), 0)
        for year in (2022, 2023):
            self.assertAlmostEqual(adjusted[str(year)].sum(), recalled[str(year)].sum(), places=8)

    def test_monthly_totals_conserved_without_year_heap(self):
        recalled = constant_series(10, {1: 30})
        adjusted, ledger = heaping.deheap_family(recalled)
        self.assertEqual(ledger["year_heap"].sum(), 0)
        month = recalled.index.to_period("M")
        pd.testing.assert_series_equal(adjusted.groupby(month).sum(), recalled.groupby(month).sum())

    def test_planted_heap_removed_and_reliable_untouched(self):
        reliable = constant_series(20, {1: 6, 2: 6, 3: 6})
        recalled = constant_series(5, {1: 40})
        daily, _ = heaping.deheap(counts_table(reliable, recalled))
        np.testing.assert_allclose(daily["reliable"], reliable.to_numpy())
        adj = daily.set_index("date")["recalled_adjusted"]
        profile = heaping.day_of_month_profile(adj)
        self.assertAlmostEqual(profile[1], profile[10], places=9)

    def test_start_of_month_stream_on_days_1_to_3_kept(self):
        recalled = constant_series(5, {1: 20, 2: 20, 3: 20})
        adjusted, ledger = heaping.deheap_family(recalled)
        self.assertAlmostEqual(ledger["heap"].sum(), 0, places=9)
        np.testing.assert_allclose(adjusted.to_numpy(), recalled.to_numpy())

    def test_naive_flatten_sets_day1_to_reference_and_keeps_month_totals(self):
        s = constant_series(10, {1: 30, 2: 5})
        flat = heaping.naive_flatten(s)
        month = s.index.to_period("M")
        np.testing.assert_allclose(flat[flat.index.day == 1], 10)
        np.testing.assert_allclose(flat.groupby(month).sum(), s.groupby(month).sum())


class ChangepointTests(unittest.TestCase):
    def test_recovers_planted_break(self):
        rng = np.random.default_rng(0)
        y = np.concatenate([np.zeros(60), np.full(40, 2.0)]) + rng.normal(0, 0.3, 100)
        fit = changepoint.segment_mean(y, max_breaks=4, min_size=10)
        self.assertEqual(fit["breaks"], [60])
        self.assertAlmostEqual(fit["means"][1], 2.0, delta=0.2)


class ForecastTests(unittest.TestCase):
    def test_seasonal_naive_uses_same_weekday_last_week(self):
        train = pd.Series(np.arange(1, 22, dtype=float), index=pd.date_range("2023-01-01", periods=21))
        fc = forecast.seasonal_naive(train, 10)
        np.testing.assert_array_equal(fc, [15, 16, 17, 18, 19, 20, 21, 15, 16, 17])


if __name__ == "__main__":
    unittest.main()
