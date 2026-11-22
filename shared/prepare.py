"""T1 shared preparation: frozen LAPD CSV -> data/processed/incidents.parquet (one row per incident).

The source is read as text and checked against its SHA-256 first, so every result traces back
to the exact frozen file. All 1,004,894 rows are kept; `in_core` marks the 2020-2023 window.

`location` (the source `LOCATION`, whitespace collapsed) is carried only so W2 can name large
address stacks; addresses are hundred-block and nothing is claimed below district level.
`premise_family` groups premise descriptions as A1 did (data/reference/premise_family_map.csv).

Columns deliberately not carried over:
- `Vict Descent`: team rule, victim descent is never used as a predictor.
- `Cross Street`: not needed by any workflow.
- `Crm Cd 1-4`: secondary codes, not used by any workflow.
- `Weapon Desc`, `Status Desc`: text labels of codes that are kept (`weapon_cd`, `status`).
`Part 1-2` is kept under the name `part`.

Run: python -m shared.prepare
"""
import hashlib
import json
import time
from pathlib import Path

import pandas as pd

from shared import paths

DATE_FORMAT = "%m/%d/%Y %I:%M:%S %p"


def sha256_of(path: Path) -> str:
    """Hash in 1 MB chunks so the 255 MB file never sits in memory twice."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_source() -> None:
    """Stop early if the frozen CSV is missing or not the exact file the team agreed on."""
    if not paths.SOURCE_CSV.exists():
        raise SystemExit(f"Source CSV not found: {paths.SOURCE_CSV}")
    actual = sha256_of(paths.SOURCE_CSV)
    if actual != paths.SOURCE_SHA256:
        raise SystemExit(f"Source CSV hash mismatch: expected {paths.SOURCE_SHA256}, got {actual}")


def blank_to_na(s: pd.Series) -> pd.Series:
    """Empty or whitespace-only text becomes missing, so null counts mean something."""
    s = s.str.strip()
    return s.mask(s == "")


def build_incidents(raw: pd.DataFrame) -> pd.DataFrame:
    """Turn the raw text table into typed snake_case columns."""
    family_map = pd.read_csv(paths.FAMILY_MAP_CSV, dtype=str)
    family = dict(zip(family_map["Crm Cd Desc"], family_map["crime_family"]))
    bureau = pd.read_csv(paths.AREA_BUREAU_CSV, dtype=str).set_index("area")["bureau"]
    # keep_default_na=False keeps the blank description as "" (it maps to "Other/public").
    premise_map = pd.read_csv(paths.PREMISE_MAP_CSV, dtype=str, keep_default_na=False)
    premise = dict(zip(premise_map["Premis Desc"], premise_map["premise_family"]))

    out = pd.DataFrame()
    out["dr_no"] = raw["DR_NO"].astype("string")
    out["date_occ"] = pd.to_datetime(raw["DATE OCC"], format=DATE_FORMAT)
    out["date_rptd"] = pd.to_datetime(raw["Date Rptd"], format=DATE_FORMAT)
    out["delay_days"] = (out["date_rptd"] - out["date_occ"]).dt.days.astype("int32")
    assert (out["delay_days"] >= 0).all(), "a report is dated before its occurrence"

    time_occ = raw["TIME OCC"].str.strip().str.zfill(4)
    out["hour"] = time_occ.str[:2].astype("int8")
    out["minute"] = time_occ.str[2:].astype("int8")

    out["area"] = raw["AREA"].str.strip().str.zfill(2).astype("string")
    out["area_name"] = raw["AREA NAME"].astype("string")
    out["bureau"] = out["area"].map(bureau).astype("string")
    assert out["bureau"].notna().all(), "an area code is missing from area_bureau.csv"
    out["rd"] = raw["Rpt Dist No"].str.strip().str.zfill(4).astype("string")
    out["part"] = raw["Part 1-2"].astype("int8")

    out["crm_cd"] = raw["Crm Cd"].str.strip().astype("string")
    out["crm_desc"] = raw["Crm Cd Desc"].astype("string")
    out["crime_family"] = raw["Crm Cd Desc"].map(family).astype("string")
    unmapped = raw.loc[out["crime_family"].isna(), "Crm Cd Desc"].unique()
    assert len(unmapped) == 0, f"crime descriptions missing from the family map: {unmapped[:5]}"

    out["mocodes"] = blank_to_na(raw["Mocodes"]).astype("string")
    out["vict_age"] = pd.to_numeric(blank_to_na(raw["Vict Age"])).astype("Int16")
    out["vict_sex"] = blank_to_na(raw["Vict Sex"]).astype("string")
    out["premis_cd"] = blank_to_na(raw["Premis Cd"]).astype("string")
    out["premis_desc"] = blank_to_na(raw["Premis Desc"]).astype("string")
    out["premise_family"] = raw["Premis Desc"].str.strip().map(premise).astype("string")
    unmapped = raw.loc[out["premise_family"].isna(), "Premis Desc"].unique()
    assert len(unmapped) == 0, f"premise descriptions missing from the premise map: {unmapped[:5]}"
    out["weapon_cd"] = blank_to_na(raw["Weapon Used Cd"]).astype("string")
    out["status"] = blank_to_na(raw["Status"]).astype("string")
    out["location"] = blank_to_na(raw["LOCATION"].str.replace(r"\s+", " ", regex=True)).astype("string")

    lat = pd.to_numeric(blank_to_na(raw["LAT"])).astype("float64")
    lon = pd.to_numeric(blank_to_na(raw["LON"])).astype("float64")
    null_island = (lat == 0) & (lon == 0)
    out["lat"] = lat.mask(null_island)
    out["lon"] = lon.mask(null_island)

    out["in_core"] = out["date_occ"].between(paths.CORE_START, paths.CORE_END)
    return out


def summary_stats(df: pd.DataFrame) -> dict:
    """Counts that tests/verify.py and the report check against."""
    key_columns = ["date_occ", "date_rptd", "crime_family", "premise_family", "location", "mocodes",
                   "vict_age", "vict_sex", "premis_cd", "weapon_cd", "status", "lat", "lon"]
    by_year = df["date_occ"].dt.year.value_counts().sort_index()
    return {
        "rows": int(len(df)),
        "rows_in_core": int(df["in_core"].sum()),
        "rows_by_occurrence_year": {str(y): int(n) for y, n in by_year.items()},
        "null_counts": {c: int(df[c].isna().sum()) for c in key_columns},
    }


def main() -> None:
    start = time.time()
    check_source()
    raw = pd.read_csv(paths.SOURCE_CSV, dtype=str, keep_default_na=False)
    df = build_incidents(raw)
    paths.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    paths.SHARED_OUTPUTS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(paths.INCIDENTS_PARQUET, index=False)
    stats = summary_stats(df)
    paths.PREPARE_STATS_JSON.write_text(json.dumps(stats, indent=2) + "\n")
    print(f"prepare: {stats['rows']:,} rows ({stats['rows_in_core']:,} in core) "
          f"-> {paths.INCIDENTS_PARQUET.name} in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
