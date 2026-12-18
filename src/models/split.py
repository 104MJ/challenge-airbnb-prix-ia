"""Découpage entraînement/test par logement, identique quelles que soient les données chargées."""
import hashlib

import pandas as pd

TEST_SHARE = 0.20
SALT = "airbnb-42"


def is_test_listing(listing_id) -> bool:
    """Renvoie True si ce logement fait partie du jeu de test mis de côté."""
    digest = hashlib.md5(f"{SALT}-{listing_id}".encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF < TEST_SHARE


def split_train_test(df: pd.DataFrame, id_col: str = "id") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Découpe les lignes pour que toutes les extractions d'un logement soient du même côté."""
    unique_ids = df[id_col].drop_duplicates()
    test_ids = set(unique_ids[unique_ids.map(is_test_listing)])
    test_mask = df[id_col].isin(test_ids)
    return df[~test_mask].copy(), df[test_mask].copy()
