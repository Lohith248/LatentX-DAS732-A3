"""W2 iteration 2: the crime mix of each reporting district, with volume removed.

A district's mix is its share of records in each crime family. Shares sum to one, so they
are not free to vary independently; the centred log-ratio (clr) transform maps them to an
ordinary space where Euclidean distance is the Aitchison distance between compositions.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score

from shared import paths

MIN_DISTRICT_RECORDS = 300
PSEUDOCOUNT = 0.5
K_RANGE = list(range(2, 9))
N_BOOTSTRAP = 50
N_INIT = 20
STABILITY_THRESHOLD = 0.8  # mean bootstrap ARI; a common bar for "the clusters come back"


def district_family_counts(incidents: pd.DataFrame) -> pd.DataFrame:
    """Records per reporting district (rows) and crime family (columns), every family kept."""
    return (incidents.groupby(["rd", "crime_family"], observed=True).size()
            .unstack(fill_value=0).sort_index(axis=0).sort_index(axis=1))


def keep_districts(counts: pd.DataFrame, min_records: int = MIN_DISTRICT_RECORDS) -> pd.DataFrame:
    return counts[counts.sum(axis=1) >= min_records]


def clr(counts: pd.DataFrame, pseudocount: float = PSEUDOCOUNT) -> pd.DataFrame:
    """Centred log-ratio of each row's shares; rows sum to zero."""
    logs = np.log(counts + pseudocount)
    return logs.sub(logs.mean(axis=1), axis=0)


def log_counts(counts: pd.DataFrame, pseudocount: float = PSEUDOCOUNT) -> pd.DataFrame:
    """The volume-carrying comparison: the same table on log counts, without closing it to shares."""
    return np.log(counts + pseudocount)


def pca(features: pd.DataFrame) -> dict:
    """Principal components of the clr table: scores per district, loadings per family, variance shares.

    Signs are fixed so that the family with the largest absolute loading on each component loads
    positively; otherwise a refit could flip a map's colours for no reason.
    """
    model = PCA(random_state=paths.SEED).fit(features)
    names = [f"PC{i + 1}" for i in range(model.n_components_)]
    loadings = pd.DataFrame(model.components_.T, index=features.columns, columns=names)
    scores = pd.DataFrame(model.transform(features), index=features.index, columns=names)
    signs = np.sign(loadings.to_numpy()[np.abs(loadings.to_numpy()).argmax(axis=0), range(len(names))])
    return {"scores": scores * signs, "loadings": loadings * signs,
            "explained": pd.Series(model.explained_variance_ratio_, index=names)}


def kmeans_labels(features, k: int, seed: int = paths.SEED) -> np.ndarray:
    return KMeans(n_clusters=k, n_init=N_INIT, random_state=seed).fit_predict(np.asarray(features))


def bootstrap_stability(features, k: int, n_boot: int = N_BOOTSTRAP, seed: int = paths.SEED) -> float:
    """Mean adjusted Rand index between the full-data k-means and k-means refitted on districts
    resampled with replacement, both used to label every district."""
    X = np.asarray(features)
    reference = kmeans_labels(X, k, seed)
    rng = np.random.default_rng(seed)
    scores = []
    for b in range(n_boot):
        sample = X[rng.integers(0, len(X), len(X))]
        model = KMeans(n_clusters=k, n_init=5, random_state=seed + b + 1).fit(sample)
        scores.append(adjusted_rand_score(reference, model.predict(X)))
    return float(np.mean(scores))


def ward_labels(features, k: int) -> np.ndarray:
    return AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(np.asarray(features))


def silhouette(features, labels) -> float:
    return float(silhouette_score(np.asarray(features), labels))


def k_selection(features: pd.DataFrame, k_range=K_RANGE) -> pd.DataFrame:
    """For each k: silhouette, bootstrap stability, and agreement with Ward's clustering."""
    rows = []
    for k in k_range:
        labels = kmeans_labels(features, k)
        rows.append({"k": k, "silhouette": silhouette(features, labels),
                     "stability_ari": bootstrap_stability(features, k),
                     "ward_ari": float(adjusted_rand_score(labels, ward_labels(features, k)))})
    return pd.DataFrame(rows)


def choose_k(selection: pd.DataFrame, threshold: float = STABILITY_THRESHOLD) -> int:
    """The largest k whose types come back under resampling (mean ARI at least `threshold`).

    More types read better on a map, so take as many as the data supports, and no more.
    """
    stable = selection[selection["stability_ari"] >= threshold]
    return int(stable["k"].max()) if not stable.empty else int(selection["k"].min())


def volume_quartile(counts: pd.DataFrame) -> pd.Series:
    """Quartile (1-4) of each district's total records."""
    return pd.qcut(counts.sum(axis=1), 4, labels=[1, 2, 3, 4]).astype(int)


def nmi(a, b) -> float:
    return float(normalized_mutual_info_score(np.asarray(a), np.asarray(b)))


def order_types(labels: np.ndarray, pc1) -> np.ndarray:
    """Renumber types 1..k by their mean PC1 score, so type numbers read along the main gradient."""
    means = pd.Series(np.asarray(pc1)).groupby(np.asarray(labels)).mean().sort_values()
    mapping = {old: new + 1 for new, old in enumerate(means.index)}
    return np.array([mapping[x] for x in labels])


def type_profiles(counts: pd.DataFrame, types) -> pd.DataFrame:
    """Each type's pooled share of each family against the city share (log2 ratio; 0 = same as the city)."""
    city = counts.sum() / counts.to_numpy().sum()
    pooled = counts.groupby(np.asarray(types)).sum()
    return np.log2(pooled.div(pooled.sum(axis=1), axis=0) / city)
