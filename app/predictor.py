"""Modèles affichés dans l'application, avec leurs scores de validation croisée."""

from src.models.predict import load_metadata, predict_all as predict_all_models

# Phrase d'explication de chaque modèle, affichée sous son prix.
DESCRIPTIONS = {
    "lightgbm": "Des arbres de décision en série : chacun corrige les erreurs des précédents.",
    "random_forest": "Beaucoup d'arbres de décision indépendants : on fait la moyenne de leurs prix.",
    "ridge": "Chaque caractéristique ajoute ou retire un pourcentage au prix.",
}


def form_choices() -> dict:
    """Quartiers, types de bien, équipements et limites appris sur les données d'entraînement."""
    return load_metadata()["choices"]


def predict_all(listing: dict) -> list[dict]:
    """Prix prédit par chaque modèle, avec son erreur moyenne pour la ville du logement."""
    metadata = load_metadata()
    results = []
    for key, price in predict_all_models(listing).items():
        scores = metadata["cv_scores"][key]
        city_scores = scores.get(listing["city"], scores["all"])
        results.append({
            "name": metadata["models"][key],
            "description": DESCRIPTIONS.get(key, ""),
            "price": price,
            "mae_eur": city_scores["mae_eur"],
        })
    return results
