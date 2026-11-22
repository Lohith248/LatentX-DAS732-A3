"""Least-squares changepoints: when did the level of a series shift, and to what?

Exact dynamic programming over all segmentations into piecewise-constant means (Bai and
Perron style), so the answer does not depend on a search heuristic. The number of breaks is
chosen by BIC, counting each break location and each segment mean as a parameter.
"""
import numpy as np
import pandas as pd


def segment_mean(y: np.ndarray, max_breaks: int = 5, min_size: int = 14) -> dict:
    """Best split of y into up to max_breaks + 1 constant-mean segments of at least min_size points.

    Returns break indices (first index of each new segment), segment means and the BIC table.
    """
    y = np.asarray(y, dtype=float)
    n = len(y)
    s1 = np.concatenate([[0.0], np.cumsum(y)])
    s2 = np.concatenate([[0.0], np.cumsum(y ** 2)])

    def sse(i: np.ndarray, j: int) -> np.ndarray:
        """Residual sum of squares of segment y[i:j] around its mean."""
        total = s1[j] - s1[i]
        return (s2[j] - s2[i]) - total ** 2 / (j - i)

    # cost[k, j]: least SSE of y[:j] with k breaks; start[k, j]: where its last segment starts.
    cost = np.full((max_breaks + 1, n + 1), np.inf)
    start = np.zeros((max_breaks + 1, n + 1), dtype=int)
    cost[0, min_size:] = sse(np.zeros(1, dtype=int), np.arange(min_size, n + 1))
    for k in range(1, max_breaks + 1):
        for j in range((k + 1) * min_size, n + 1):
            i = np.arange(k * min_size, j - min_size + 1)
            candidates = cost[k - 1, i] + sse(i, j)
            best = int(np.argmin(candidates))
            cost[k, j], start[k, j] = candidates[best], i[best]

    rows = [{"breaks": k, "sse": cost[k, n], "bic": n * np.log(cost[k, n] / n) + (2 * k + 1) * np.log(n)}
            for k in range(max_breaks + 1) if np.isfinite(cost[k, n])]
    table = pd.DataFrame(rows)
    k = int(table.loc[table["bic"].idxmin(), "breaks"])

    breaks, j = [], n
    for level in range(k, 0, -1):
        j = start[level, j]
        breaks.append(int(j))
    breaks = sorted(breaks)
    edges = [0, *breaks, n]
    means = [float(y[a:b].mean()) for a, b in zip(edges[:-1], edges[1:])]
    return {"breaks": breaks, "means": means, "bic": table}


def segment_series(series: pd.Series, max_breaks: int = 5, min_size: int = 14) -> dict:
    """segment_mean on a dated series; break positions are returned as dates."""
    fit = segment_mean(series.to_numpy(), max_breaks, min_size)
    edges = [0, *fit["breaks"], len(series)]
    segments = [{"start": series.index[a], "end": series.index[b - 1], "mean": m}
                for a, b, m in zip(edges[:-1], edges[1:], fit["means"])]
    return {"break_dates": [series.index[b] for b in fit["breaks"]], "segments": segments, "bic": fit["bic"]}
