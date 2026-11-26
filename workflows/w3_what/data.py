"""Read W3's small committed outputs. Used by the figure export and by the app, which must run
without data/processed/ and never refits a classifier."""
import json

import pandas as pd

from shared import paths

OUT = paths.ROOT / "workflows" / "w3_what" / "outputs"
MO_CODES_CSV = paths.REFERENCE_DIR / "mo_codes.csv"


def results() -> dict:
    return json.loads((OUT / "results.json").read_text())


def mo_lookup() -> pd.Series:
    """MO code -> description, from the LAPD lookup (rev. 07/19)."""
    return pd.read_csv(MO_CODES_CSV, dtype=str).set_index("code")["description"]


def code_stats() -> pd.DataFrame:
    """Every studied code: records, frequency, purity, top family, description."""
    return pd.read_csv(OUT / "code_stats.csv", dtype={"code": str})


def code_family_counts() -> pd.DataFrame:
    """Coded records without vehicle theft: records per studied code (rows) and family (columns)."""
    return pd.read_csv(OUT / "code_family_counts.csv", dtype={"code": str}).set_index("code")


def blank_rates() -> pd.DataFrame:
    return pd.read_csv(OUT / "blank_rates.csv").set_index("crime_family")


def threshold_grid() -> pd.DataFrame:
    return pd.read_csv(OUT / "threshold_grid.csv")


def rules() -> pd.DataFrame:
    """Association rules after cleaning (all mined at the lowest thresholds the app offers)."""
    return pd.read_csv(OUT / "rules_after.csv", dtype=str).astype(
        {"support": float, "confidence": float, "lift": float})


def rules_before() -> pd.DataFrame:
    return pd.read_csv(OUT / "rules_before.csv", dtype=str).astype(
        {"support": float, "confidence": float, "lift": float})


def importance() -> pd.DataFrame:
    return pd.read_csv(OUT / "importance.csv")


def idtheft_signature() -> pd.DataFrame:
    return pd.read_csv(OUT / "idtheft_signature.csv", dtype={"code": str})
