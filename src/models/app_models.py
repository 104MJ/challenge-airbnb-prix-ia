"""Les modèles proposés dans l'application : nom affiché, fichier et fonction de construction."""
from src.models.pipelines import make_lightgbm, make_random_forest_light, make_ridge

APP_MODELS = {
    "lightgbm": {"label": "LightGBM", "file": "lightgbm.joblib", "make": make_lightgbm},
    "random_forest": {"label": "Forêt aléatoire", "file": "random_forest.joblib", "make": make_random_forest_light},
    "ridge": {"label": "Ridge", "file": "ridge.joblib", "make": make_ridge},
}
DEFAULT_MODEL = "lightgbm"
