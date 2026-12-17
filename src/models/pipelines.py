"""Pipelines des modèles : variables + estimateur, entraînés sur log(prix), prédictions en euros."""
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.features.build import CATEGORICAL_FEATURES, NUMERIC_FEATURES, ListingFeatures

# Les tailles entrent dans le modèle linéaire en log(1 + x) : le prix augmente moins vite que la taille,
# et les valeurs brutes font exploser exp(prédiction) pour les très grands logements.
COUNT_FEATURES = ["accommodates", "bedrooms", "beds", "bathrooms"]
OTHER_NUMERIC = [c for c in NUMERIC_FEATURES if c not in COUNT_FEATURES]


def log_target(regressor) -> TransformedTargetRegressor:
    """Apprend sur log(prix), renvoie les prédictions en euros."""
    return TransformedTargetRegressor(regressor=regressor, func=np.log, inverse_func=np.exp)


def make_ridge(top_amenities: int = 50) -> TransformedTargetRegressor:
    """Modèle linéaire : variables numériques standardisées, catégories en one-hot, équipements, Ridge avec choix de alpha par validation croisée."""
    preprocess = ColumnTransformer([
        ("count", make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p),
                                StandardScaler()), COUNT_FEATURES),
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), OTHER_NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), CATEGORICAL_FEATURES),
        ("amen", "passthrough", make_column_selector(pattern="^amenity_")),
    ])
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("preprocess", preprocess),
        ("model", RidgeCV(alphas=np.logspace(-2, 3, 12))),
    ])
    return log_target(pipe)


class CategoryDtypes(BaseEstimator, TransformerMixin):
    """Convertit les colonnes texte en type « category » pour que LightGBM les découpe directement."""

    def __init__(self, columns):
        self.columns = columns

    def fit(self, X, y=None):
        self.categories_ = {c: sorted(X[c].dropna().unique()) for c in self.columns}
        return self

    def transform(self, X):
        X = X.copy()
        for c in self.columns:
            X[c] = pd.Categorical(X[c], categories=self.categories_[c])
        return X


def make_lightgbm(top_amenities: int = 200, **params) -> TransformedTargetRegressor:
    """Gradient boosting sur les mêmes variables, catégories gérées directement.

    Réglages choisis le 17/12/2026 sur un découpage groupé 80/20 de l'entraînement (voir notebook 06) :
    255 feuilles, la moitié des colonnes par arbre, 200 équipements, 1 300 arbres.
    """
    defaults = dict(n_estimators=1300, learning_rate=0.05, num_leaves=255, min_child_samples=50,
                    subsample=0.8, subsample_freq=1, colsample_bytree=0.5,
                    random_state=42, verbose=-1)
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("categories", CategoryDtypes(CATEGORICAL_FEATURES)),
        ("model", LGBMRegressor(**{**defaults, **params})),
    ])
    return log_target(pipe)
