"""Lignes et colonnes utilisées pour la modélisation, conformément à docs/DECISIONS.md."""
import pandas as pd

from src.models.split import split_train_test

INPUT_COLUMNS = [
    "city", "snapshot_date", "latitude", "longitude", "neighbourhood", "property_type",
    "room_type", "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_shared",
    "amenities", "minimum_nights",
]
READ_COLUMNS = ["id", "price", "price_period", "long_stay"] + INPUT_COLUMNS


def load_modeling_data(path, periods=("depuis_2026_03",),
                       extra_columns=()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lignes d'entraînement et de test : périodes de prix choisies, séjours courts, découpage par id.

    Le côté test dépend uniquement d'une empreinte de l'id (src/models/split.py). Filtrer les
    périodes avant le découpage donne donc les mêmes côtés que découper d'abord : un logement
    de test n'arrive jamais en entraînement par ses extractions plus anciennes.
    extra_columns : colonnes hors modèle principal, chargées seulement pour les essais du notebook 07.
    """
    df = pd.read_parquet(path, columns=READ_COLUMNS + list(extra_columns), filters=[("price_period", "in", list(periods))])
    df = df[~df["long_stay"].fillna(False).astype(bool)]
    train, test = split_train_test(df)
    return train.reset_index(drop=True), test.reset_index(drop=True)


def xyg(df: pd.DataFrame):
    """Variables d'entrée, cible en euros et id des logements pour la validation croisée groupée."""
    return df[INPUT_COLUMNS], df["price"], df["id"]
