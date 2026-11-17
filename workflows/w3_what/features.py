"""W3 inputs: MO baskets, context features, blank-field flags, the time split, and code statistics.

Never used as a feature: victim descent (never a predictor), `part` and `status` (fixed by the
crime code or decided after the event), `crm_cd` and `crm_desc` (they are the label).
"""
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer

from shared import paths

COLUMNS = ["date_occ", "delay_days", "hour", "area", "premise_family", "vict_age", "vict_sex", "weapon_cd",
           "mocodes", "crime_family", "in_core"]
TRAIN_YEARS, TEST_YEAR = (2020, 2022), 2023
MIN_CODE_RECORDS = 500                 # a code must be on this many coded records to be studied
KNOWN_SEX = {"M", "F"}                 # everything else (blank, X, H, -) counts as not recorded


def load(incidents: pd.DataFrame) -> pd.DataFrame:
    """2020-2023 records with the fields W3 uses, blanks made explicit."""
    df = incidents.loc[incidents["in_core"], [c for c in COLUMNS if c != "in_core"]].reset_index(drop=True)
    df["year"] = df["date_occ"].dt.year
    df["mocodes"] = df["mocodes"].astype(object).where(df["mocodes"].notna(), "")
    df["mo_blank"] = df["mocodes"] == ""
    df["age_blank"] = df["vict_age"].fillna(0).astype(int) <= 0
    df["sex_blank"] = ~df["vict_sex"].astype(object).isin(KNOWN_SEX)
    df["weapon_present"] = df["weapon_cd"].notna()
    return df


def baskets(mocodes: pd.Series) -> tuple[sparse.csr_matrix, list[str]]:
    """Binary record-by-code matrix (a code listed twice on one record counts once)."""
    vec = CountVectorizer(token_pattern=r"\b\d{4}\b", binary=True, lowercase=False, dtype=np.int8)
    X = vec.fit_transform(mocodes)
    return X.tocsr(), list(vec.get_feature_names_out())


def code_stats(X: sparse.csr_matrix, codes: list[str], family: pd.Series, coded: np.ndarray) -> pd.DataFrame:
    """Per code, over coded records: records, frequency (share of coded records), purity (share in its
    top family) and that family."""
    Xc = X[coded]
    fam = pd.Categorical(family[coded])
    onehot = sparse.csr_matrix((np.ones(len(fam)), (np.arange(len(fam)), fam.codes)),
                               shape=(len(fam), len(fam.categories)))
    by_family = np.asarray((Xc.T @ onehot).todense())          # codes x families
    records = by_family.sum(axis=1)
    top = by_family.argmax(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        purity = by_family.max(axis=1) / records
    return pd.DataFrame({"code": codes, "records": records.astype(int), "frequency": records / Xc.shape[0],
                         "purity": purity, "top_family": np.asarray(fam.categories)[top]})


def removed_codes(stats: pd.DataFrame, purity: float, frequency: float) -> dict[str, set]:
    """Codes that name the family (purity at or above `purity`) and codes on almost everything
    (frequency above `frequency`), among the studied codes."""
    studied = stats[stats["records"] >= MIN_CODE_RECORDS]
    return {"definitional": set(studied.loc[studied["purity"] >= purity, "code"]),
            "generic": set(studied.loc[studied["frequency"] > frequency, "code"])}


def kept_codes(stats: pd.DataFrame, purity: float, frequency: float) -> list[str]:
    studied = stats[stats["records"] >= MIN_CODE_RECORDS]
    drop = set().union(*removed_codes(stats, purity, frequency).values())
    return [c for c in studied["code"] if c not in drop]


def context_frame(df: pd.DataFrame) -> pd.DataFrame:
    """The context features: when, where, what kind of place, who (age and sex only), weapon present, delay.
    Categorical columns are pandas categories so the tree model can split on them natively."""
    return pd.DataFrame({
        "hour": df["hour"].astype(int),
        "weekday": df["date_occ"].dt.day_of_week,
        "month": df["date_occ"].dt.month,
        "area": df["area"].astype("category"),
        "premise_family": df["premise_family"].astype("category"),
        "vict_age": df["vict_age"].fillna(0).astype(int).clip(lower=0),
        "vict_sex": df["vict_sex"].astype(object).fillna("blank").astype("category"),
        "weapon_present": df["weapon_present"].astype(int),
        "delay_days": np.log1p(df["delay_days"].clip(lower=0)),
    })


def split(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Time-ordered split: train on 2020-2022, test on 2023."""
    train = df["year"].between(*TRAIN_YEARS).to_numpy()
    return train, (df["year"] == TEST_YEAR).to_numpy()


def sample(mask: np.ndarray, n: int, seed: int = paths.SEED) -> np.ndarray:
    """Indices of a fixed random sample of n rows where mask is true (all of them if fewer)."""
    idx = np.flatnonzero(mask)
    if len(idx) <= n:
        return idx
    return np.sort(np.random.default_rng(seed).choice(idx, n, replace=False))


def cramers_v(a, b) -> float:
    """Cramer's V between two categorical variables (no bias correction; n is large)."""
    from scipy.stats import chi2_contingency
    table = pd.crosstab(np.asarray(a), np.asarray(b)).to_numpy()
    chi2 = chi2_contingency(table, correction=False)[0]
    return float(np.sqrt(chi2 / (table.sum() * (min(table.shape) - 1))))
