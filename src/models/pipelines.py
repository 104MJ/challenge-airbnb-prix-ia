"""Pipelines des modèles : variables + estimateur, entraînés sur log(prix), prédictions en euros."""
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Lasso, RidgeCV
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, OrdinalEncoder, StandardScaler

from src.features.build import CATEGORICAL_FEATURES, CITY_CENTERS, NUMERIC_FEATURES, ListingFeatures

# Les tailles entrent dans le modèle linéaire en log(1 + x) : le prix augmente moins vite que la taille,
# et les valeurs brutes font exploser exp(prédiction) pour les très grands logements.
COUNT_FEATURES = ["accommodates", "bedrooms", "beds", "bathrooms"]
OTHER_NUMERIC = [c for c in NUMERIC_FEATURES if c not in COUNT_FEATURES]


def log_target(regressor) -> TransformedTargetRegressor:
    """Apprend sur log(prix), renvoie les prédictions en euros."""
    return TransformedTargetRegressor(regressor=regressor, func=np.log, inverse_func=np.exp)


def linear_preprocess() -> ColumnTransformer:
    """Préparation commune aux modèles linéaires : tailles en log, standardisation, one-hot, équipements."""
    return ColumnTransformer([
        ("count", make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p),
                                StandardScaler()), COUNT_FEATURES),
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), OTHER_NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), CATEGORICAL_FEATURES),
        ("amen", "passthrough", make_column_selector(pattern="^amenity_")),
    ])


def make_ridge(top_amenities: int = 50) -> TransformedTargetRegressor:
    """Ridge : modèle linéaire avec pénalité sur la taille des coefficients, alpha choisi par validation croisée."""
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("preprocess", linear_preprocess()),
        ("model", RidgeCV(alphas=np.logspace(-2, 3, 12))),
    ])
    return log_target(pipe)


def make_lasso(alpha: float = 0.0001, top_amenities: int = 50) -> TransformedTargetRegressor:
    """Lasso : modèle linéaire dont la pénalité met certains coefficients exactement à zéro (sélection de variables)."""
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("preprocess", linear_preprocess()),
        ("model", Lasso(alpha=alpha, max_iter=5000, random_state=42)),
    ])
    return log_target(pipe)


class KnnSpace(BaseEstimator, TransformerMixin):
    """Espace de distance du KNN : position en km, tailles standardisées, type de chambre, ville.

    Les poids sont un choix : 1 unité = KM_PER_UNIT km, ou un écart-type de taille. La ville reçoit
    un poids élevé pour que les voisins soient toujours dans la même ville.
    """

    KM_PER_UNIT = 1.0
    CITY_WEIGHT = 100.0
    SIZES = ["accommodates", "bedrooms", "beds", "bathrooms"]

    def fit(self, X: pd.DataFrame, y=None):
        sizes = np.log1p(X[self.SIZES].astype(float))
        self.medians_ = sizes.median()
        self.means_, self.stds_ = sizes.mean(), sizes.std()
        self.room_types_ = sorted(X["room_type"].dropna().unique())
        self.cities_ = sorted(X["city"].dropna().unique())
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        centers = X["city"].map(CITY_CENTERS)
        lat0, lon0 = centers.str[0].astype(float), centers.str[1].astype(float)
        x_km = (X["longitude"].astype(float) - lon0) * 111.32 * np.cos(np.radians(lat0))
        y_km = (X["latitude"].astype(float) - lat0) * 110.57
        sizes = (np.log1p(X[self.SIZES].astype(float)).fillna(self.medians_) - self.means_) / self.stds_
        rooms = np.column_stack([(X["room_type"] == r).astype(float) for r in self.room_types_])
        cities = np.column_stack([(X["city"] == c).astype(float) * self.CITY_WEIGHT for c in self.cities_])
        return np.column_stack([x_km / self.KM_PER_UNIT, y_km / self.KM_PER_UNIT, sizes.to_numpy(), rooms, cities])


def make_knn(n_neighbors: int = 120) -> TransformedTargetRegressor:
    """KNN : moyenne des log-prix des k logements les plus proches (position, taille, type de chambre)."""
    pipe = Pipeline([
        ("space", KnnSpace()),
        ("model", KNeighborsRegressor(n_neighbors=n_neighbors, weights="distance", n_jobs=-1)),
    ])
    return log_target(pipe)


def make_random_forest(top_amenities: int = 100, **params) -> TransformedTargetRegressor:
    """Forêt aléatoire : moyenne de nombreux arbres, chacun appris sur un échantillon de lignes et de variables."""
    defaults = dict(n_estimators=100, max_features=0.33, min_samples_leaf=3, max_samples=0.3,
                    n_jobs=-1, random_state=42)
    encode = ColumnTransformer(
        [("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                                encoded_missing_value=-1), CATEGORICAL_FEATURES)],
        remainder="passthrough",
    )
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("encode", encode),
        ("model", RandomForestRegressor(**{**defaults, **params})),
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


def make_random_forest_light(**params) -> TransformedTargetRegressor:
    """Forêt aléatoire allégée pour l'application : 20 lignes minimum par feuille.

    La version du notebook 05 (3 lignes par feuille) pèse 145 Mo une fois exportée, au-delà de la
    limite de GitHub (100 Mo). Celle-ci pèse environ 22 Mo.
    """
    return make_random_forest(**{"min_samples_leaf": 20, **params})
