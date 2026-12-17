"""Rows and columns used for modelling, in line with docs/DECISIONS.md."""
import pandas as pd

from src.models.split import split_train_test

INPUT_COLUMNS = [
    "city", "snapshot_date", "latitude", "longitude", "neighbourhood", "property_type",
    "room_type", "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_shared",
    "amenities", "minimum_nights",
]
READ_COLUMNS = ["id", "price", "price_period", "long_stay"] + INPUT_COLUMNS


def load_modeling_data(path, periods=("depuis_2026_03",)) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train/test rows: chosen price periods, short stays only, split by listing id.

    The test side is decided by a hash of the id alone (src/models/split.py), so filtering
    periods before splitting gives the same sides as splitting first: a test listing never
    reaches training through its older snapshots.
    """
    df = pd.read_parquet(path, columns=READ_COLUMNS, filters=[("price_period", "in", list(periods))])
    df = df[~df["long_stay"].fillna(False).astype(bool)]
    train, test = split_train_test(df)
    return train.reset_index(drop=True), test.reset_index(drop=True)


def xyg(df: pd.DataFrame):
    """Features, target in euros and listing ids for grouped CV."""
    return df[INPUT_COLUMNS], df["price"], df["id"]
