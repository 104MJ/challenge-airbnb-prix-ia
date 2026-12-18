"""Mesures d'erreur en euros et validation croisée groupée."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

RANDOM_STATE = 42
N_SPLITS = 5


def regression_metrics(y_true, y_pred) -> dict:
    """Renvoie la MAE, la RMSE, l'erreur relative médiane et le R², prix en euros."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "mae_eur": mean_absolute_error(y_true, y_pred),
        "rmse_eur": np.sqrt(mean_squared_error(y_true, y_pred)),
        "median_rel_error": np.median(np.abs(y_pred - y_true) / y_true),
        "r2": r2_score(y_true, y_pred),
    }


def cross_validate_model(model, X: pd.DataFrame, y: pd.Series, groups: pd.Series) -> pd.DataFrame:
    """Note un modèle en validation croisée groupée : une ligne par pli, plus la moyenne et l'écart-type."""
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


def out_of_fold_predictions(model, X: pd.DataFrame, y: pd.Series, groups: pd.Series) -> np.ndarray:
    """Prédiction de chaque ligne par le modèle du pli qui n'a pas vu son logement."""
    folds = GroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    preds = np.empty(len(y))
    for train_idx, valid_idx in folds.split(X, y, groups):
        fitted = clone(model).fit(X.iloc[train_idx], y.iloc[train_idx])
        preds[valid_idx] = fitted.predict(X.iloc[valid_idx])
    return preds


def metrics_by(y, preds, by: pd.Series) -> pd.DataFrame:
    """Mesures sur l'ensemble et pour chaque valeur de `by` (par exemple la ville)."""
    y = pd.Series(np.asarray(y, dtype=float), index=by.index)
    preds = pd.Series(preds, index=by.index)
    rows = {"all": regression_metrics(y, preds)}
    for key, idx in by.groupby(by).groups.items():
        rows[key] = {**regression_metrics(y[idx], preds[idx]), "rows": len(idx)}
    rows["all"]["rows"] = len(y)
    return pd.DataFrame(rows).T
