"""Fast unit tests for W2 on synthetic data. Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workflows.w2_where import hotspots, mix, spatial  # noqa: E402


def grid_points(n: int = 20) -> np.ndarray:
    """An n x n square grid of points 1 km apart."""
    xs, ys = np.meshgrid(np.arange(n) * 1000.0, np.arange(n) * 1000.0)
    return np.column_stack([xs.ravel(), ys.ravel()])


class ProjectionTests(unittest.TestCase):
    def test_one_degree_of_latitude_is_111_km(self):
        _, y = spatial.project([spatial.LAT0, spatial.LAT0 + 1], [spatial.LON0, spatial.LON0])
        self.assertAlmostEqual((y[1] - y[0]) / 1000, 111.2, delta=0.1)

    def test_ring_centroid_of_a_square(self):
        x = np.array([0, 2, 2, 0, 0.0])
        y = np.array([0, 0, 2, 2, 0.0])
        self.assertEqual(spatial.ring_centroid(x, y), (1.0, 1.0))


class LogRatioTests(unittest.TestCase):
    def test_rows_sum_to_zero(self):
        counts = pd.DataFrame(np.random.default_rng(1).integers(0, 500, (30, 10)))
        self.assertLess(float(mix.clr(counts).sum(axis=1).abs().max()), 1e-12)

    def test_volume_is_removed(self):
        """Scaling a district's counts (more records, same mix) leaves its clr row unchanged."""
        row = pd.DataFrame([[10, 20, 70], [100, 200, 700]])
        out = mix.clr(row, pseudocount=0)
        np.testing.assert_allclose(out.iloc[0], out.iloc[1])


class SpatialTestTests(unittest.TestCase):
    def setUp(self):
        self.xy = grid_points()
        self.nbrs = spatial.neighbours(self.xy)

    def test_join_count_detects_a_planted_pattern(self):
        halves = (self.xy[:, 0] >= 10_000).astype(int)  # left and right half of the grid
        result = spatial.join_count_test(halves, self.nbrs, n_perm=99)
        self.assertGreater(result["observed"], result["perm_max"])
        self.assertLessEqual(result["p_value"], 0.01)

    def test_join_count_ignores_shuffled_labels(self):
        shuffled = np.random.default_rng(7).permutation((self.xy[:, 0] >= 10_000).astype(int))
        result = spatial.join_count_test(shuffled, self.nbrs, n_perm=99)
        self.assertGreater(result["p_value"], 0.05)

    def test_morans_i_sign(self):
        gradient = self.xy[:, 0] + self.xy[:, 1]
        self.assertGreater(spatial.morans_i(gradient, self.nbrs), 0.8)
        noise = np.random.default_rng(3).normal(size=len(self.xy))
        self.assertLess(abs(spatial.morans_i(noise, self.nbrs)), 0.1)


class DbscanTests(unittest.TestCase):
    def test_weights_equal_repeated_records(self):
        """DBSCAN on distinct coordinates weighted by count = DBSCAN on every record."""
        rng = np.random.default_rng(5)
        stacks = pd.DataFrame({"x": rng.uniform(0, 2000, 300).round(-1), "y": rng.uniform(0, 2000, 300).round(-1)})
        stacks = stacks.drop_duplicates().reset_index(drop=True)
        stacks["records"] = rng.integers(1, 6, len(stacks))
        weighted = hotspots.dbscan_labels(stacks, 150, 12)
        repeated = stacks.loc[stacks.index.repeat(stacks["records"])].assign(records=1)
        unweighted = hotspots.dbscan_labels(repeated, 150, 12)
        first = pd.Series(unweighted, index=repeated.index).groupby(level=0).first()
        np.testing.assert_array_equal(weighted >= 0, first.to_numpy() >= 0)


class ChooseKTests(unittest.TestCase):
    def test_largest_stable_k(self):
        selection = pd.DataFrame({"k": [2, 3, 4, 5], "stability_ari": [0.95, 0.83, 0.79, 0.81]})
        self.assertEqual(mix.choose_k(selection), 5)
        self.assertEqual(mix.choose_k(selection.iloc[:3]), 3)


if __name__ == "__main__":
    unittest.main()
