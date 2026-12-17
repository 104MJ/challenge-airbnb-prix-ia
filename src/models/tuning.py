"""Comparaison rapide de réglages sur un découpage groupé 80/20 de l'entraînement."""
import time

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src.features.build import CATEGORICAL_FEATURES, ListingFeatures
from src.models.data import INPUT_COLUMNS
from src.models.evaluate import metrics_by
from src.models.pipelines import CategoryDtypes

BASE_PARAMS = dict(learning_rate=0.05, num_leaves=127, min_child_samples=50, subsample=0.8,
                   subsample_freq=1, colsample_bytree=0.8, random_state=42, verbose=-1,
                   n_estimators=6000)


def holdout_split(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Met de côté 20 % des logements de l'entraînement pour comparer les réglages."""
    fit_idx, valid_idx = next(GroupShuffleSplit(1, test_size=0.2, random_state=42)
                              .split(train, groups=train["id"]))
    return train.iloc[fit_idx], train.iloc[valid_idx]


def holdout_score(fit_rows: pd.DataFrame, valid_rows: pd.DataFrame, top_amenities: int = 50,
                  period_flag: bool = False, **params) -> dict:
    """Entraîne LightGBM avec arrêt anticipé sur la validation et renvoie ses scores en euros.

    period_flag ajoute une variable « prix depuis mars 2026 » (1) ou « ancien prix » (0).
    """
    start = time.time()
    features = ListingFeatures(top_amenities=top_amenities).fit(fit_rows[INPUT_COLUMNS])
    categories = CategoryDtypes(CATEGORICAL_FEATURES)
    fit_x = categories.fit_transform(features.transform(fit_rows[INPUT_COLUMNS]))
    valid_x = categories.transform(features.transform(valid_rows[INPUT_COLUMNS]))
    if period_flag:
        fit_x["recent_price"] = (fit_rows["price_period"] == "depuis_2026_03").astype(float).to_numpy()
        valid_x["recent_price"] = 1.0
    model = lgb.LGBMRegressor(**{**BASE_PARAMS, **params})
    model.fit(fit_x, np.log(fit_rows["price"]), eval_set=[(valid_x, np.log(valid_rows["price"]))],
              eval_metric="l1", callbacks=[lgb.early_stopping(150, verbose=False)])
    scores = metrics_by(valid_rows["price"], np.exp(model.predict(valid_x)), valid_rows["city"])
    return {
        "lignes d'entraînement": len(fit_rows),
        "arbres": model.best_iteration_,
        "MAE (€)": scores.loc["all", "mae_eur"],
        "MAE Paris (€)": scores.loc["paris", "mae_eur"],
        "MAE Lyon (€)": scores.loc["lyon", "mae_eur"],
        "R²": scores.loc["all", "r2"],
        "durée (s)": round(time.time() - start),
    }
