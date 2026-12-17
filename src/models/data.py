"""Rows and columns used for modelling, in line with docs/DECISIONS.md."""
import pandas as pd

from src.models.split import split_train_test

INPUT_COLUMNS = [
    "city", "latitude", "longitude", "neighbourhood", "property_type", "room_type",
    "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_shared", "amenities",
    "minimum_nights",
]


def load_modeling_data(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split by listing id first, then keep current-period, short-stay rows on both sides."""
    df = pd.read_parquet(path)
    train, test = split_train_test(df)
    keep = lambda d: d[(d["price_period"] == "depuis_2026_03") & ~d["long_stay"].fillna(False)]
    return keep(train).reset_index(drop=True), keep(test).reset_index(drop=True)


def xyg(df: pd.DataFrame):
    """Features, target in euros and listing ids for grouped CV."""
    return df[INPUT_COLUMNS], df["price"], df["id"]
