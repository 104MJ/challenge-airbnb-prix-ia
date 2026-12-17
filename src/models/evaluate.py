"""Regression metrics in euros and grouped cross-validation."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

RANDOM_STATE = 42
N_SPLITS = 5


def regression_metrics(y_true, y_pred) -> dict:
    """Return MAE, RMSE, median relative error and R², prices in euros."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "mae_eur": mean_absolute_error(y_true, y_pred),
        "rmse_eur": np.sqrt(mean_squared_error(y_true, y_pred)),
        "median_rel_error": np.median(np.abs(y_pred - y_true) / y_true),
        "r2": r2_score(y_true, y_pred),
    }


def cross_validate_model(model, X: pd.DataFrame, y: pd.Series, groups: pd.Series) -> pd.DataFrame:
    """Score a model with grouped K-fold CV; one row per fold plus mean and std."""
    folds = GroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    rows = []
    for fold, (train_idx, valid_idx) in enumerate(folds.split(X, y, groups)):
        fitted = clone(model).fit(X.iloc[train_idx], y.iloc[train_idx])
        scores = regression_metrics(y.iloc[valid_idx], fitted.predict(X.iloc[valid_idx]))
        rows.append({"fold": fold, **scores})
    results = pd.DataFrame(rows).set_index("fold")
    results.loc["mean"] = results.mean()
    results.loc["std"] = results.drop(index="mean").std()
    return results
