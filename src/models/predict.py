"""Prédiction du prix d'un logement, utilisée par l'application."""
import json
from datetime import date
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.models.data import INPUT_COLUMNS

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"


@lru_cache(maxsize=1)
def load_model():
    """Charge le pipeline exporté une seule fois."""
    return joblib.load(MODELS_DIR / "pipeline.joblib")


@lru_cache(maxsize=1)
def load_metadata() -> dict:
    """Choix du formulaire et informations sur le modèle."""
    return json.loads((MODELS_DIR / "metadata.json").read_text(encoding="utf-8"))


def predict_price(listing: dict) -> float:
    """Prix prédit par nuit, en euros, pour un logement décrit avec les colonnes du contrat.

    Latitude et longitude absentes : centre du quartier. Date absente : date du jour.
    """
    listing = dict(listing)
    if listing.get("minimum_nights", 1) >= 30:
        raise ValueError("Séjours de 30 nuits minimum ou plus : hors du périmètre du modèle.")
    if listing.get("latitude") is None or listing.get("longitude") is None:
        centre = load_metadata()["choices"]["cities"][listing["city"]]["neighbourhoods"][listing["neighbourhood"]]
        listing.update(latitude=centre["latitude"], longitude=centre["longitude"])
    listing.setdefault("snapshot_date", pd.Timestamp(date.today()))
    listing.setdefault("amenities", [])
    listing.setdefault("bathrooms_shared", False)
    row = pd.DataFrame([{col: listing.get(col) for col in INPUT_COLUMNS}])
    return float(load_model().predict(row)[0])
