"""Train/test split grouped by listing, stable across data loads."""
import hashlib

import pandas as pd

TEST_SHARE = 0.20
SALT = "airbnb-42"


def is_test_listing(listing_id) -> bool:
    """Return True if this listing belongs to the held-out test set."""
    digest = hashlib.md5(f"{SALT}-{listing_id}".encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF < TEST_SHARE


def split_train_test(df: pd.DataFrame, id_col: str = "id") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows so that every snapshot of a listing lands on the same side."""
    unique_ids = df[id_col].drop_duplicates()
    test_ids = set(unique_ids[unique_ids.map(is_test_listing)])
    test_mask = df[id_col].isin(test_ids)
    return df[~test_mask].copy(), df[test_mask].copy()
