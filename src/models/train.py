"""Entraîne le modèle final sur la partie entraînement et l'exporte pour l'application.

Usage :
    python -m src.models.train
Écrit models/pipeline.joblib et models/metadata.json.
"""
import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd

from src.models.data import load_modeling_data, xyg
from src.models.pipelines import make_lightgbm

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA = PROJECT_ROOT / "data" / "processed" / "listings_clean.parquet"
MODELS_DIR = PROJECT_ROOT / "models"
CV_RESULTS = PROJECT_ROOT / "reports" / "results_06.csv"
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
    """Scores de validation croisée du modèle retenu (notebook 06), pour l'affichage dans l'application."""
    if not CV_RESULTS.exists():
        print(f"{CV_RESULTS} absent : lancer le notebook 06 pour ajouter les scores.")
        return {}
    table = pd.read_csv(CV_RESULTS, index_col=0)
    return {
        city: {"mae_eur": round(float(row["mae_eur"]), 1),
               "median_rel_error": round(float(row["median_rel_error"]), 3)}
        for city, row in table.iterrows()
    }


def main() -> None:
    train, _ = load_modeling_data(DATA)
    X, y, _ = xyg(train)
    model = make_lightgbm().fit(X, y)
    MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODELS_DIR / "pipeline.joblib", compress=3)
    features = model.regressor_.named_steps["features"]
    metadata = {
        "trained_on": date.today().isoformat(),
        "training_rows": len(train),
        "training_listings": int(train["id"].nunique()),
        "scope": "séjours de moins de 30 nuits minimum, prix depuis mars 2026",
        "choices": form_choices(train, features.amenities_),
        "cv_scores": cv_scores(),
    }
    (MODELS_DIR / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Modèle entraîné sur {len(train):,} lignes, enregistré dans {MODELS_DIR}.")


if __name__ == "__main__":
    main()
