"""W3 iteration 2: what MO codes say about behaviour once the paperwork signal is removed.

Lift of a code for a family is P(family | code) / P(family): above 1 the code is over-represented
in that family. Association rules are mined with FP-growth on baskets of codes plus one item for
the crime family, so rules ending in a family can be counted before and after cleaning. Rules
describe co-occurrence on the form, never a cause.
"""
import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import association_rules, fpgrowth
from scipy import sparse

MIN_SUPPORT = 0.005
MIN_LIFT = 1.5
FAMILY_PREFIX = "family="
STRONG_CONFIDENCE = 0.9


def lift_table(X: sparse.csr_matrix, codes: list[str], keep: list[str], family: pd.Series) -> pd.DataFrame:
    """Codes (rows) by families (columns): lift of each kept code for each family."""
    idx = [codes.index(c) for c in keep]
    fam = pd.Categorical(family)
    onehot = sparse.csr_matrix((np.ones(len(fam)), (np.arange(len(fam)), fam.codes)),
                               shape=(len(fam), len(fam.categories)))
    joint = np.asarray((X[:, idx].T @ onehot).todense())          # codes x families
    p_family = np.asarray(onehot.sum(axis=0)).ravel() / len(fam)
    p_family_given_code = joint / joint.sum(axis=1, keepdims=True)
    return pd.DataFrame(p_family_given_code / p_family, index=keep, columns=list(fam.categories))


def basket_frame(X: sparse.csr_matrix, codes: list[str], keep: list[str], family: pd.Series) -> pd.DataFrame:
    """Boolean basket table: one column per kept code and one per family."""
    idx = [codes.index(c) for c in keep]
    items = pd.DataFrame.sparse.from_spmatrix(X[:, idx].astype(bool), columns=keep)
    fams = pd.get_dummies(family.reset_index(drop=True), prefix="family", prefix_sep="=").astype(bool)
    return pd.concat([items.sparse.to_dense().astype(bool), fams], axis=1)


def mine(baskets: pd.DataFrame, min_support: float = MIN_SUPPORT, min_lift: float = MIN_LIFT) -> pd.DataFrame:
    """FP-growth itemsets, then rules with lift of at least `min_lift`; itemsets and items as text."""
    itemsets = fpgrowth(baskets, min_support=min_support, use_colnames=True, max_len=3)
    if itemsets.empty:
        return pd.DataFrame(columns=["antecedents", "consequents", "support", "confidence", "lift"])
    rules = association_rules(itemsets, metric="lift", min_threshold=min_lift)
    rules = rules[["antecedents", "consequents", "support", "confidence", "lift"]].copy()
    for side in ["antecedents", "consequents"]:
        rules[side] = rules[side].map(lambda s: " + ".join(sorted(s)))
    return rules.sort_values("lift", ascending=False, ignore_index=True)


def family_rules(rules: pd.DataFrame) -> pd.DataFrame:
    """Rules from codes alone to a single family: the classification rules hidden in the baskets."""
    is_family = rules["consequents"].str.startswith(FAMILY_PREFIX) & ~rules["consequents"].str.contains(r" \+ ")
    return rules[is_family & ~rules["antecedents"].str.contains(FAMILY_PREFIX, regex=False)]


def rule_summary(rules: pd.DataFrame) -> dict:
    fr = family_rules(rules)
    return {"rules": int(len(rules)), "family_rules": int(len(fr)),
            "family_rules_conf_90": int((fr["confidence"] >= STRONG_CONFIDENCE).sum()),
            "median_lift": float(rules["lift"].median()) if len(rules) else 0.0}


def spread(lift: pd.DataFrame, min_lift: float = 1.0) -> pd.Series:
    """How many families each code is over-represented in (lift above `min_lift`)."""
    return (lift > min_lift).sum(axis=1)
