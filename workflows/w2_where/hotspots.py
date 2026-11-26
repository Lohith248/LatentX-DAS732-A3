"""W2 iteration 1: records stacked on single coordinates, and what DBSCAN calls a hotspot.

DBSCAN runs on the distinct coordinates, each weighted by its number of records, so the
result is identical to running it on every record but about 11 times smaller.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.cluster import DBSCAN

from workflows.w2_where import spatial

RADII_M = [25, 50, 100, 150, 200, 300]
MIN_RECORDS = [50, 100, 200]
FIGURE_RADII = [50, 100, 200]      # the three settings drawn side by side
FIGURE_MIN_RECORDS = 100
SMALL_CLUSTER = 3                  # "a cluster of three or fewer coordinates is an address, not an area"
# Hundred-block addresses of the largest stacks and the public place there. Added by hand from
# the places' published street addresses; anything not listed stays an address.
PLACE_NAMES = {
    "800 N ALAMEDA ST": "Union Station",
    "700 S FIGUEROA ST": "FIGat7th mall",
    "9300 TAMPA AV": "Northridge Fashion Center",
    "10200 SANTA MONICA BL": "Westfield Century City",
    "6800 HOLLYWOOD BL": "Ovation Hollywood",
    "100 THE GROVE DR": "The Grove",
    "700 W 7TH ST": "The Bloc",
    "6600 TOPANGA CANYON BL": "Westfield Topanga",
}


def _top(located: pd.DataFrame, keys: list[str], column: str) -> pd.DataFrame:
    """Most frequent value of `column` at each key, with its count (ties go to the first alphabetically)."""
    n = located.groupby(keys + [column], observed=True).size().rename("n").reset_index()
    return n.sort_values(["n", column], ascending=[False, True]).drop_duplicates(keys).set_index(keys)


def coordinate_stacks(incidents: pd.DataFrame) -> pd.DataFrame:
    """One row per distinct located coordinate: position, records, distinct addresses, what is reported there."""
    located = incidents.dropna(subset=["lat", "lon"])
    keys = ["lat", "lon"]
    g = located.groupby(keys, observed=True)
    stacks = g.size().rename("records").to_frame()
    stacks["addresses"] = g["location"].nunique()
    stacks["top_location"] = _top(located, keys, "location")["location"]
    stacks["area_name"] = _top(located, keys, "area_name")["area_name"]
    family = _top(located, keys, "crime_family")
    stacks["top_family"] = family["crime_family"]
    stacks["top_family_share"] = family["n"] / stacks["records"]
    stacks = stacks.reset_index().sort_values(["records", "lat", "lon"], ascending=[False, True, True],
                                              ignore_index=True)
    stacks["x"], stacks["y"] = spatial.project(stacks["lat"], stacks["lon"])
    return stacks


def dbscan_labels(stacks: pd.DataFrame, radius_m: float, min_records: int) -> np.ndarray:
    """Cluster id per coordinate (-1 = noise). A core point needs min_records records within radius_m."""
    model = DBSCAN(eps=radius_m, min_samples=min_records, n_jobs=-1)
    return model.fit_predict(stacks[["x", "y"]].to_numpy(), sample_weight=stacks["records"].to_numpy())


def cluster_summary(stacks: pd.DataFrame, labels: np.ndarray) -> dict:
    """How many clusters, how many are single addresses, and how much of the city the largest one holds."""
    clustered = stacks.assign(label=labels).query("label >= 0")
    if clustered.empty:
        return {"clusters": 0, "share_small": 0.0, "largest_share": 0.0, "clustered_share": 0.0,
                "median_coordinates": 0.0}
    by_cluster = clustered.groupby("label").agg(coordinates=("records", "size"), records=("records", "sum"))
    total = float(stacks["records"].sum())
    return {"clusters": int(len(by_cluster)),
            "share_small": float((by_cluster["coordinates"] <= SMALL_CLUSTER).mean()),
            "largest_share": float(by_cluster["records"].max() / total),
            "clustered_share": float(by_cluster["records"].sum() / total),
            "median_coordinates": float(by_cluster["coordinates"].median())}


def sensitivity_grid(stacks: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every (radius, min records) setting: a summary table, and the label of each coordinate per setting."""
    rows, labels = [], {}
    for radius in RADII_M:
        for min_records in MIN_RECORDS:
            lab = dbscan_labels(stacks, radius, min_records)
            labels[f"r{radius}_m{min_records}"] = lab.astype(np.int32)
            rows.append({"radius_m": radius, "min_records": min_records, **cluster_summary(stacks, lab),
                         "division_spearman": division_spearman(stacks, lab)})
    return pd.DataFrame(rows), pd.DataFrame(labels)


def division_spearman(stacks: pd.DataFrame, labels: np.ndarray) -> float:
    """Rank correlation between hotspot records per division and all records per division."""
    total = stacks.groupby("area_name")["records"].sum()
    hot = stacks[labels >= 0].groupby("area_name")["records"].sum().reindex(total.index, fill_value=0)
    return float(spearmanr(hot, total).statistic)


def ranked_curve(stacks: pd.DataFrame) -> dict:
    """Concentration of records on coordinates."""
    r = stacks["records"].to_numpy()  # already sorted, largest first
    cum = np.cumsum(r) / r.sum()
    return {"coordinates": int(len(r)), "records": int(r.sum()),
            "coords_with_100_plus": int((r >= 100).sum()),
            "share_records_on_100_plus": float(r[r >= 100].sum() / r.sum()),
            "share_records_top_1pct_coords": float(cum[int(np.ceil(0.01 * len(r))) - 1]),
            "coords_holding_half_of_records": int(np.searchsorted(cum, 0.5) + 1),
            "single_record_coords": int((r == 1).sum())}
