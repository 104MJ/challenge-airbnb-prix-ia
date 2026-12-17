"""Model pipelines: features + estimator, trained on log(price), predicting euros."""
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

# Size counts enter the linear model as log(1 + x): price grows less than proportionally with size,
# and raw counts make exp(prediction) explode on very large listings.
COUNT_FEATURES = ["accommodates", "bedrooms", "beds", "bathrooms"]
OTHER_NUMERIC = [c for c in NUMERIC_FEATURES if c not in COUNT_FEATURES]


def log_target(regressor) -> TransformedTargetRegressor:
    """Fit on log(price), return predictions in euros."""
    return TransformedTargetRegressor(regressor=regressor, func=np.log, inverse_func=np.exp)


def make_ridge(top_amenities: int = 50) -> TransformedTargetRegressor:
    """Linear baseline: scaled numerics, one-hot categories, amenity flags, Ridge with CV on alpha."""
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
    """Cast text columns to pandas 'category' so LightGBM splits on them natively."""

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


def make_lightgbm(top_amenities: int = 50, **params) -> TransformedTargetRegressor:
    """Gradient boosting on the same features; categories handled natively."""
    # Larger trees than LightGBM's defaults: with ~470k rows, 31 leaves under-fits
    # (grouped CV, 17/12/2026: MAE 86.8 EUR with 31 leaves and 600 trees, 83.3 EUR with these values).
    defaults = dict(n_estimators=1500, learning_rate=0.05, num_leaves=127, min_child_samples=50,
                    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                    random_state=42, verbose=-1)
    pipe = Pipeline([
        ("features", ListingFeatures(top_amenities=top_amenities)),
        ("categories", CategoryDtypes(CATEGORICAL_FEATURES)),
        ("model", LGBMRegressor(**{**defaults, **params})),
    ])
    return log_target(pipe)
