"""Read W2's small committed outputs. Used by the figure export and by the app, which must run
without data/processed/ and never refits DBSCAN."""
import json

import pandas as pd

from shared import paths
from workflows.w2_where import spatial

OUT = paths.ROOT / "workflows" / "w2_where" / "outputs"


def results() -> dict:
    return json.loads((OUT / "results.json").read_text())


def coordinate_stacks() -> pd.DataFrame:
    """Distinct coordinates, largest stack first, with projected x and y in metres."""
    stacks = pd.read_parquet(OUT / "coordinate_stacks.parquet")
    stacks["x"], stacks["y"] = spatial.project(stacks["lat"], stacks["lon"])
    return stacks


def dbscan_labels(radius_m: int, min_records: int) -> pd.Series:
    """Cluster id of every coordinate (same order as coordinate_stacks) for one grid setting."""
    return pd.read_parquet(OUT / "dbscan_labels.parquet", columns=[f"r{radius_m}_m{min_records}"]).iloc[:, 0]


def dbscan_grid() -> pd.DataFrame:
    return pd.read_csv(OUT / "dbscan_grid.csv")


def district_table() -> pd.DataFrame:
    """Every district code: family counts, total, division, bureau, centre (metres), polygon flag."""
    return pd.read_csv(OUT / "district_table.csv", dtype={"rd": str})


def district_scores() -> pd.DataFrame:
    return pd.read_csv(OUT / "district_scores.csv", dtype={"rd": str})


def k_selection() -> pd.DataFrame:
    return pd.read_csv(OUT / "k_selection.csv")


def loadings() -> pd.DataFrame:
    return pd.read_csv(OUT / "loadings.csv").set_index("crime_family")


def polygons() -> pd.DataFrame:
    return spatial.district_polygons()
