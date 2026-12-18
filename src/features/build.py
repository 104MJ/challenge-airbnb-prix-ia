"""Création des variables, commune à l'entraînement et à l'application."""
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

# Point de référence de chaque ville (les distances en km partent d'ici).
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
CATEGORICAL_FEATURES = ["city", "room_type", "property_type", "neighbourhood", "month"]


def haversine_km(lat1, lon1, lat2, lon2):
    """Distance à vol d'oiseau en km."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


class ListingFeatures(BaseEstimator, TransformerMixin):
    """Transforme les colonnes du contrat en variables du modèle ; apprend les équipements les plus fréquents."""

    def __init__(self, top_amenities: int = 50, coordinates: bool = True):
        self.top_amenities = top_amenities
        self.coordinates = coordinates

    def fit(self, X: pd.DataFrame, y=None):
        counts = Counter(a for items in X["amenities"] for a in items)
        self.amenities_ = [a for a, _ in counts.most_common(self.top_amenities)]
        return self

    def _amenity_matrix(self, amenities: pd.Series) -> np.ndarray:
        """Une colonne par équipement appris, 1 si le logement l'a (calcul vectorisé)."""
        lists = [list(a) if a is not None else [] for a in amenities]
        lengths = np.fromiter((len(a) for a in lists), dtype=int, count=len(lists))
        matrix = np.zeros((len(lists), len(self.amenities_)))
        if lengths.sum():
            flat = [a for items in lists for a in items]
            codes = pd.Categorical(flat, categories=self.amenities_).codes
            rows = np.repeat(np.arange(len(lists)), lengths)
            matrix[rows[codes >= 0], codes[codes >= 0]] = 1.0
        return matrix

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
        if self.coordinates:
            # La position brute permet aux arbres de repérer directement les zones chères. Ridge ignore
            # ces colonnes (absentes de NUMERIC_FEATURES) : une droite en latitude n'a pas de sens.
            out["latitude"] = X["latitude"].astype(float)
            out["longitude"] = X["longitude"].astype(float)
        out["n_amenities"] = X["amenities"].map(lambda a: len(a) if a is not None else 0).astype(float)
        # Mois du devis (saisonnalité). L'application passe la date du jour.
        out["month"] = pd.to_datetime(X["snapshot_date"]).dt.month.astype(str)
        for col in ["city", "room_type", "property_type", "neighbourhood"]:
            out[col] = X[col].astype(object).where(X[col].notna(), "missing")
        flags = pd.DataFrame(self._amenity_matrix(X["amenities"]), index=X.index,
                             columns=self.amenity_columns())
        return pd.concat([out, flags], axis=1)

    def amenity_columns(self) -> list[str]:
        return [f"amenity_{i}" for i in range(len(self.amenities_))]
