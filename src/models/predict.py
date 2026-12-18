"""Prédiction du prix d'un logement, utilisée par l'application."""
import json
from datetime import date
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.models.app_models import APP_MODELS, DEFAULT_MODEL
from src.models.data import INPUT_COLUMNS

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"


@lru_cache(maxsize=None)
def load_model(name: str = DEFAULT_MODEL):
    """Charge un modèle exporté une seule fois (lightgbm, random_forest ou ridge)."""
    return joblib.load(MODELS_DIR / APP_MODELS[name]["file"])


@lru_cache(maxsize=1)
def load_metadata() -> dict:
    """Choix du formulaire et informations sur le modèle."""
    return json.loads((MODELS_DIR / "metadata.json").read_text(encoding="utf-8"))


def predict_price(listing: dict, model: str = DEFAULT_MODEL) -> float:
    """Prix prédit par nuit, en euros, pour un logement décrit avec les colonnes du contrat.

    model : "lightgbm" (par défaut), "random_forest" ou "ridge".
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
    return float(load_model(model).predict(row)[0])


def predict_all(listing: dict) -> dict:
    """Prix prédit par chaque modèle de l'application : {"lightgbm": 182.4, ...}."""
    return {name: predict_price(listing, name) for name in APP_MODELS}
