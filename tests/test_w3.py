"""Fast unit tests for W3 on a small made-up table. Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workflows.w3_what import classify, features as F, rules  # noqa: E402

# Code 0001 names family A; 0002 is on almost everything; 0003 and 0004 are shared.
MOCODES = pd.Series(["0001 0002", "0001 0002 0003", "0001", "0002 0003", "0002 0004", "0002 0003 0004",
                     "0002 0004", "", "0001 0002 0004", "0002 0003"])
FAMILY = pd.Series(["A", "A", "A", "B", "B", "B", "C", "C", "A", "C"])


class BasketTests(unittest.TestCase):
    def setUp(self):
        self.X, self.codes = F.baskets(MOCODES)
        self.coded = (MOCODES != "").to_numpy()

    def test_baskets_are_binary_and_complete(self):
        self.assertEqual(self.codes, ["0001", "0002", "0003", "0004"])
        self.assertEqual(int(self.X.sum()), sum(len(m.split()) for m in MOCODES))
        self.assertEqual(int(self.X.max()), 1)
        self.assertEqual(F.baskets(pd.Series(["0001 0001"]))[0].sum(), 1)  # listed twice counts once

    def test_purity_and_frequency(self):
        stats = F.code_stats(self.X, self.codes, FAMILY, self.coded).set_index("code")
        self.assertEqual(stats.loc["0001", "purity"], 1.0)
        self.assertEqual(stats.loc["0001", "top_family"], "A")
        self.assertAlmostEqual(stats.loc["0002", "frequency"], 8 / 9)
        self.assertAlmostEqual(stats.loc["0003", "purity"], 2 / 4)

    def test_cleaning_removes_definitional_and_generic_codes(self):
        stats = F.code_stats(self.X, self.codes, FAMILY, self.coded)
        stats["records"] = F.MIN_CODE_RECORDS  # treat every code as common enough to study
        removed = F.removed_codes(stats, purity=0.9, frequency=0.5)
        self.assertEqual(removed, {"definitional": {"0001"}, "generic": {"0002"}})
        self.assertEqual(F.kept_codes(stats, 0.9, 0.5), ["0003", "0004"])


class LiftAndRuleTests(unittest.TestCase):
    def test_lift(self):
        X, codes = F.baskets(MOCODES)
        lift = rules.lift_table(X, codes, ["0001", "0004"], FAMILY)
        self.assertAlmostEqual(lift.loc["0001", "A"], 1.0 / 0.4)  # all its records are A; A is 40% of records
        self.assertEqual(lift.loc["0001", "B"], 0.0)

    def test_family_rules_are_found(self):
        X, codes = F.baskets(MOCODES)
        mined = rules.mine(rules.basket_frame(X, codes, codes, FAMILY), min_support=0.2, min_lift=1.2)
        fr = rules.family_rules(mined)
        self.assertIn(("0001", "family=A"), set(zip(fr["antecedents"], fr["consequents"])))


class StatisticTests(unittest.TestCase):
    def test_cramers_v(self):
        a = np.repeat(["x", "y"], 500)
        self.assertAlmostEqual(F.cramers_v(a, a), 1.0)
        rng = np.random.default_rng(0)
        self.assertLess(F.cramers_v(rng.choice(["x", "y"], 5000), rng.choice(["p", "q", "r"], 5000)), 0.05)

    def test_group_importance_finds_the_column_the_label_depends_on(self):
        rng = np.random.default_rng(1)
        X = pd.DataFrame({"signal": rng.integers(0, 2, 2000), "noise": rng.integers(0, 2, 2000)})
        y = np.where(X["signal"] == 1, "A", "B")
        model = classify.fit_trees(X, y)
        imp = classify.group_importance(model, X, y, {"signal": ["signal"], "noise": ["noise"]}).set_index("group")
        self.assertGreater(imp.loc["signal", "macro_f1_drop"], 0.3)
        self.assertLess(abs(imp.loc["noise", "macro_f1_drop"]), 0.02)

    def test_time_split(self):
        df = pd.DataFrame({"year": [2020, 2021, 2022, 2023, 2024]})
        train, test = F.split(df)
        self.assertEqual(train.tolist(), [True, True, True, False, False])
        self.assertEqual(test.tolist(), [False, False, False, True, False])


if __name__ == "__main__":
    unittest.main()
