"""All paths and project-wide constants, so no module hard-codes a location or a date."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE_CSV = ROOT.parent / "A1" / "Crime_Data_from_2020_to_2024.csv"
SOURCE_SHA256 = "6f0d7e066dd98b4f755041185e2e2573cc8779841126a1110dea7fb00a53373f"

REFERENCE_DIR = ROOT / "data" / "reference"
FAMILY_MAP_CSV = REFERENCE_DIR / "crime_family_map.csv"
AREA_BUREAU_CSV = REFERENCE_DIR / "area_bureau.csv"
PREMISE_MAP_CSV = REFERENCE_DIR / "premise_family_map.csv"

PROCESSED_DIR = ROOT / "data" / "processed"
INCIDENTS_PARQUET = PROCESSED_DIR / "incidents.parquet"
SHARED_OUTPUTS = ROOT / "shared" / "outputs"
PREPARE_STATS_JSON = SHARED_OUTPUTS / "prepare_stats.json"

# Comparable window: occurrence dates in these four full years.
CORE_START = "2020-01-01"
CORE_END = "2023-12-31"
# LAPD moved to a new records system on this date; the legacy file is incomplete afterwards.
TRANSITION_DATE = "2024-03-07"

SEED = 732
