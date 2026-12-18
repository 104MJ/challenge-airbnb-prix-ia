"""Entraîne les modèles de l'application sur la partie entraînement et les exporte.

Usage :
    python -m src.models.train
Écrit un fichier .joblib par modèle de src/models/app_models.py, et models/metadata.json.
"""
import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd

from src.models.data import load_modeling_data, xyg
from src.models.app_models import APP_MODELS, DEFAULT_MODEL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA = PROJECT_ROOT / "data" / "processed" / "listings_clean.parquet"
MODELS_DIR = PROJECT_ROOT / "models"
CV_RESULTS = PROJECT_ROOT / "reports" / "results_app.csv"
MIN_ROWS_PER_CHOICE = 50


def form_choices(train: pd.DataFrame, amenities: list[str]) -> dict:
    """Valeurs proposées par l'application, apprises sur les données d'entraînement."""
    cities = {}
    for city, d in train.groupby("city"):
        hoods = d.groupby("neighbourhood")[["latitude", "longitude"]].median().round(5)
        types = d["property_type"].value_counts()
        cities[city] = {
            "neighbourhoods": {n: {"latitude": r.latitude, "longitude": r.longitude} for n, r in hoods.iterrows()},
            "property_types": types[types >= MIN_ROWS_PER_CHOICE].index.tolist(),
        }
    return {
        "cities": cities,
        "room_types": train["room_type"].value_counts().index.tolist(),
        "amenities": amenities,
        "limits": {
            "accommodates": [1, int(train["accommodates"].quantile(0.999))],
            "bedrooms": [0, int(train["bedrooms"].quantile(0.999))],
            "beds": [0, int(train["beds"].quantile(0.999))],
            "bathrooms": [0, float(train["bathrooms"].quantile(0.999))],
            "minimum_nights": [1, 29],
        },
    }


def cv_scores() -> dict:
    """Scores de validation croisée de chaque modèle, par ville (notebook 08), pour l'application."""
    if not CV_RESULTS.exists():
        print(f"{CV_RESULTS} absent : lancer le notebook 08 pour ajouter les scores.")
        return {}
    table = pd.read_csv(CV_RESULTS)
    return {
        name: {
            row["ville"]: {"mae_eur": round(float(row["mae_eur"]), 1),
                           "median_rel_error": round(float(row["median_rel_error"]), 3)}
            for _, row in table[table["modèle"] == name].iterrows()
        }
        for name in APP_MODELS
    }


def main() -> None:
    train, _ = load_modeling_data(DATA)
    X, y, _ = xyg(train)
    MODELS_DIR.mkdir(exist_ok=True)
    amenities = None
    for name, spec in APP_MODELS.items():
        model = spec["make"]().fit(X, y)
        joblib.dump(model, MODELS_DIR / spec["file"], compress=3)
        if name == DEFAULT_MODEL:
            amenities = model.regressor_.named_steps["features"].amenities_
        print(f"Modèle « {spec['label']} » entraîné, enregistré dans {MODELS_DIR / spec['file']}.")
    metadata = {
        "trained_on": date.today().isoformat(),
        "training_rows": len(train),
        "training_listings": int(train["id"].nunique()),
        "scope": "séjours de moins de 30 nuits minimum, prix depuis mars 2026",
        "models": {name: spec["label"] for name, spec in APP_MODELS.items()},
        "default_model": DEFAULT_MODEL,
        "choices": form_choices(train, amenities),
        "cv_scores": cv_scores(),
    }
    (MODELS_DIR / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Modèles entraînés sur {len(train):,} lignes.".replace(",", " "))


if __name__ == "__main__":
    main()
