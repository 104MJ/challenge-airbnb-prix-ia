"""Feature engineering shared by training and the web app."""
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

# Reference point of each city (km distances are computed from here).
CITY_CENTERS = {
    "bordeaux": (44.8419, -0.5741),     # place de la Comédie
    "lyon": (45.7578, 4.8320),          # place Bellecour
    "paris": (48.8566, 2.3522),         # Hôtel de Ville
    "pays-basque": (43.4832, -1.5586),  # Biarritz, centre
}

NUMERIC_FEATURES = [
    "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_shared",
    "log_minimum_nights", "dist_center_km", "n_amenities",
]
CATEGORICAL_FEATURES = ["city", "room_type", "property_type", "neighbourhood"]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


class ListingFeatures(BaseEstimator, TransformerMixin):
    """Turn contract columns into model features; learns the top amenities on fit."""

    def __init__(self, top_amenities: int = 50):
        self.top_amenities = top_amenities

    def fit(self, X: pd.DataFrame, y=None):
        counts = Counter(a for items in X["amenities"] for a in items)
        self.amenities_ = [a for a, _ in counts.most_common(self.top_amenities)]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=X.index)
        for col in ["accommodates", "bedrooms", "beds", "bathrooms"]:
            out[col] = pd.to_numeric(X[col], errors="coerce").astype(float)
        out["bathrooms_shared"] = X["bathrooms_shared"].astype("boolean").astype(float)
        out["log_minimum_nights"] = np.log1p(X["minimum_nights"].astype(float))
        centers = X["city"].map(CITY_CENTERS)
        out["dist_center_km"] = haversine_km(
            X["latitude"].astype(float), X["longitude"].astype(float),
            centers.str[0].astype(float), centers.str[1].astype(float),
        )
        out["n_amenities"] = X["amenities"].map(len).astype(float)
        for col in CATEGORICAL_FEATURES:
            out[col] = X[col].astype(object).where(X[col].notna(), "missing")
        sets = X["amenities"].map(set)
        flags = {f"amenity_{i}": sets.map(lambda s, a=a: a in s).astype(float)
                 for i, a in enumerate(self.amenities_)}
        return pd.concat([out, pd.DataFrame(flags, index=X.index)], axis=1)

    def amenity_columns(self) -> list[str]:
        return [f"amenity_{i}" for i in range(len(self.amenities_))]
