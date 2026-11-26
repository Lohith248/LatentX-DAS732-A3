"""Space for W2: projection to metres, district polygons, neighbours and the two spatial tests.

Coordinates are projected with an equirectangular projection centred on Los Angeles. Across
the city (about 50 km) its scale error is well under 1%, far below the hundred-block rounding
of the addresses themselves, so no GIS library is needed.
"""
import json

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

from shared import paths

LAT0, LON0 = 34.05, -118.25
EARTH_RADIUS_M = 6_371_008.8
POLYGONS_GEOJSON = paths.REFERENCE_DIR / "reporting_districts.geojson"
N_NEIGHBOURS = 6
N_PERMUTATIONS = 499


def project(lat, lon) -> tuple[np.ndarray, np.ndarray]:
    """Latitude and longitude in degrees -> x, y in metres from (LAT0, LON0)."""
    lat, lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    x = np.radians(lon - LON0) * np.cos(np.radians(LAT0)) * EARTH_RADIUS_M
    y = np.radians(lat - LAT0) * EARTH_RADIUS_M
    return x, y


def ring_centroid(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Area centroid of one closed ring (shoelace formula)."""
    cross = x[:-1] * y[1:] - x[1:] * y[:-1]
    area = cross.sum() / 2
    return float(((x[:-1] + x[1:]) * cross).sum() / (6 * area)), float(((y[:-1] + y[1:]) * cross).sum() / (6 * area))


def district_polygons() -> pd.DataFrame:
    """One row per LAPD reporting-district polygon: rd as the 4-character code, projected outer ring, centroid.

    Only the outer ring is kept: the maps fill districts, and holes are not needed for that.
    """
    features = json.loads(POLYGONS_GEOJSON.read_text())["features"]
    rows = []
    for f in features:
        lon, lat = np.asarray(f["geometry"]["coordinates"][0], dtype=float).T
        x, y = project(lat, lon)
        cx, cy = ring_centroid(x, y)
        rows.append({"rd": f"{int(f['properties']['REPDIST']):04d}", "x": x, "y": y, "cx": cx, "cy": cy})
    return pd.DataFrame(rows)


def district_centres(incidents: pd.DataFrame, polygons: pd.DataFrame) -> pd.DataFrame:
    """Centre of every district code in the records: the polygon centroid where a polygon exists,
    otherwise the median projected coordinate of its located records."""
    located = incidents.dropna(subset=["lat", "lon"])
    x, y = project(located["lat"], located["lon"])
    median = pd.DataFrame({"rd": located["rd"].to_numpy(), "x": x, "y": y}).groupby("rd").median()
    centres = median.rename(columns={"x": "cx", "y": "cy"})
    centres["has_polygon"] = centres.index.isin(polygons["rd"])
    poly = polygons.set_index("rd")[["cx", "cy"]]
    matched = centres.index[centres["has_polygon"]]
    centres.loc[matched, ["cx", "cy"]] = poly.loc[matched].to_numpy()
    return centres


def neighbours(xy: np.ndarray, k: int = N_NEIGHBOURS) -> np.ndarray:
    """Indices of each point's k nearest other points, shape (n, k)."""
    _, idx = NearestNeighbors(n_neighbors=k + 1).fit(xy).kneighbors(xy)
    return idx[:, 1:]


def same_type_share(labels: np.ndarray, nbrs: np.ndarray) -> float:
    """Share of (district, neighbour) pairs whose labels match: the join-count statistic as a share."""
    labels = np.asarray(labels)
    return float((labels[nbrs] == labels[:, None]).mean())


def join_count_test(labels: np.ndarray, nbrs: np.ndarray, n_perm: int = N_PERMUTATIONS,
                    seed: int = paths.SEED) -> dict:
    """Observed same-type share against shuffles of the labels over the same neighbour graph."""
    rng = np.random.default_rng(seed)
    observed = same_type_share(labels, nbrs)
    perms = np.array([same_type_share(rng.permutation(labels), nbrs) for _ in range(n_perm)])
    return {"observed": observed, "perm_mean": float(perms.mean()), "perm_max": float(perms.max()),
            "p_value": float((1 + (perms >= observed).sum()) / (n_perm + 1)), "n_perm": n_perm}


def morans_i(values: np.ndarray, nbrs: np.ndarray) -> float:
    """Moran's I with row-standardised k-nearest-neighbour weights."""
    z = np.asarray(values, dtype=float) - np.mean(values)
    return float((z * z[nbrs].mean(axis=1)).sum() / (z ** 2).sum())


def moran_test(values: np.ndarray, nbrs: np.ndarray, n_perm: int = N_PERMUTATIONS, seed: int = paths.SEED) -> dict:
    """Moran's I against shuffles of the values over the same neighbour graph."""
    rng = np.random.default_rng(seed)
    observed = morans_i(values, nbrs)
    perms = np.array([morans_i(rng.permutation(values), nbrs) for _ in range(n_perm)])
    return {"I": observed, "perm_mean": float(perms.mean()), "perm_max": float(perms.max()),
            "p_value": float((1 + (perms >= observed).sum()) / (n_perm + 1)), "n_perm": n_perm}
