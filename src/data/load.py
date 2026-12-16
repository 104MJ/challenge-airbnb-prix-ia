"""Chargement des fichiers listings.csv.gz bruts, avec un schéma commun à toutes les extractions."""

from collections.abc import Iterator
from pathlib import Path

import pandas as pd

from src.data.download import load_sources, raw_path

ID_COLUMNS = ["id", "last_scraped"]
TARGET = "price"

# Informations connues dès la création de l'annonce.
LISTING_COLUMNS = [
    "latitude", "longitude", "neighbourhood_cleansed", "property_type", "room_type",
    "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_text", "amenities",
    "minimum_nights", "maximum_nights", "instant_bookable",
]

# Profil de l'hôte : existe avant l'annonce si l'hôte a déjà un compte.
HOST_COLUMNS = [
    "host_since", "host_is_superhost", "host_listings_count", "host_total_listings_count",
    "host_response_rate", "host_acceptance_rate", "host_identity_verified",
    "host_has_profile_pic", "calculated_host_listings_count",
]

# Historique de l'annonce : avis et disponibilités, absents pour un nouveau logement.
HISTORY_COLUMNS = [
    "has_availability", "availability_30", "availability_60", "availability_90",
    "availability_365", "number_of_reviews", "number_of_reviews_ltm", "first_review",
    "last_review", "review_scores_rating", "review_scores_accuracy",
    "review_scores_cleanliness", "review_scores_checkin", "review_scores_communication",
    "review_scores_location", "review_scores_value", "reviews_per_month",
]

# Les colonnes calculées à partir du prix (price_quote_*, estimated_revenue_l365d)
# ne figurent dans aucune liste : elles ne sont jamais lues.
RAW_COLUMNS = ID_COLUMNS + [TARGET] + LISTING_COLUMNS + HOST_COLUMNS + HISTORY_COLUMNS


def load_snapshot(city: str, date: str, path: Path | None = None) -> pd.DataFrame:
    """Lit une extraction : colonnes de RAW_COLUMNS en texte, absentes remplies de NA."""
    path = path or raw_path(city, date)
    df = pd.read_csv(path, usecols=lambda c: c in RAW_COLUMNS, dtype=str)
    # Une colonne absente du fichier serait créée en float : on force le texte partout.
    df = df.reindex(columns=RAW_COLUMNS).astype("str")
    df.insert(1, "city", city)
    df.insert(2, "snapshot_date", pd.Timestamp(date))
    return df


def iter_snapshots(city: str | None = None) -> Iterator[tuple[str, str]]:
    """Parcourt les couples (ville, date) de la configuration dont le fichier est présent."""
    for name, info in load_sources()["cities"].items():
        if city and name != city:
            continue
        for date in info["dates"]:
            if raw_path(name, date).exists():
                yield name, date
            else:
                print(f"Fichier absent, ignoré : {name} {date} (lancer python -m src.data.download)")

