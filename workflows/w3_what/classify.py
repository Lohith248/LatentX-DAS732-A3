"""W3 models: gradient-boosted trees for the crime family, a multinomial logistic baseline, and the
measurements made on them (scores, confusion, grouped permutation importance)."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from shared import paths

MAX_ITER = 200


def fit_trees(X: pd.DataFrame, y: np.ndarray, seed: int = paths.SEED) -> HistGradientBoostingClassifier:
    """Gradient-boosted trees; pandas categories are split on natively. Early stopping is off so every
    fit runs the same number of rounds."""
    model = HistGradientBoostingClassifier(max_iter=MAX_ITER, learning_rate=0.1, early_stopping=False,
                                           categorical_features="from_dtype", random_state=seed)
    return model.fit(X, y)


def fit_logistic(X: pd.DataFrame, y: np.ndarray):
    """Multinomial logistic regression: one-hot categories, standardised numbers."""
    categorical = [c for c in X.columns if isinstance(X[c].dtype, pd.CategoricalDtype)]
    numeric = [c for c in X.columns if c not in categorical]
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
                              ("num", StandardScaler(), numeric)])
    return make_pipeline(prep, LogisticRegression(max_iter=1000)).fit(X, y)


def scores(y_true, y_pred, families: list[str]) -> dict:
    """Accuracy, macro F1, recall per family, and the row-normalised confusion matrix (true x predicted)."""
    cm = confusion_matrix(y_true, y_pred, labels=families)
    with np.errstate(invalid="ignore"):
        share = cm / cm.sum(axis=1, keepdims=True)
    return {"accuracy": float(accuracy_score(y_true, y_pred)),
            "macro_f1": float(f1_score(y_true, y_pred, labels=families, average="macro", zero_division=0)),
            "recall": dict(zip(families, recall_score(y_true, y_pred, labels=families, average=None,
                                                      zero_division=0).round(6).tolist())),
            "confusion": np.nan_to_num(share).round(6).tolist(), "n": int(len(y_true))}


def group_importance(model, X: pd.DataFrame, y: np.ndarray, groups: dict[str, list[str]],
                     n_repeats: int = 3, seed: int = paths.SEED) -> pd.DataFrame:
    """Drop in macro F1 when all columns of a group are shuffled together (rows permuted jointly, so
    the group's internal structure is kept and only its link to the label is broken)."""
    rng = np.random.default_rng(seed)
    base = f1_score(y, model.predict(X), average="macro")
    rows = []
    for name, cols in groups.items():
        drops = []
        for _ in range(n_repeats):
            shuffled = X.copy()
            order = rng.permutation(len(X))
            shuffled[cols] = X[cols].iloc[order].to_numpy()
            for c in cols:  # keep the category dtype the model was fitted with
                if isinstance(X[c].dtype, pd.CategoricalDtype):
                    shuffled[c] = pd.Categorical(shuffled[c], categories=X[c].cat.categories)
            drops.append(base - f1_score(y, model.predict(shuffled), average="macro"))
        rows.append({"group": name, "columns": len(cols), "macro_f1_drop": float(np.mean(drops)),
                     "sd": float(np.std(drops))})
    return pd.DataFrame(rows).sort_values("macro_f1_drop", ascending=False, ignore_index=True)
