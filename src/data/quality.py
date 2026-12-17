"""Contrôles de qualité des données : prix manquants, rupture du prix, lien avec le devis."""

import json

import numpy as np
import pandas as pd

from src.data.clean import clean_snapshot, parse_price
from src.data.download import raw_path
from src.data.load import load_snapshot


def listing_prices(city: str, date: str) -> pd.Series:
    """Prix par logement (index = id) pour une extraction, lignes sans prix exclues."""
    raw = load_snapshot(city, date)
    prices = pd.Series(parse_price(raw["price"]).values, index=raw["id"].values)
    return prices.dropna()


def price_change_same_listings(city: str, date_a: str, date_b: str) -> dict:
    """Compare le prix des mêmes logements entre deux extractions."""
    a, b = listing_prices(city, date_a), listing_prices(city, date_b)
    common = a.index.intersection(b.index)
    ratio = b[common] / a[common]
    return {
        "city": city, "from": date_a, "to": date_b, "common_listings": len(common),
        "median_ratio": round(float(ratio.median()), 2),
        "q25_ratio": round(float(ratio.quantile(0.25)), 2),
        "q75_ratio": round(float(ratio.quantile(0.75)), 2),
        "identical_share": round(float((ratio.round(3) == 1).mean()), 3),
    }


def missing_price_profile(city: str, date: str) -> pd.DataFrame:
    """Compare les annonces avec et sans prix : signes d'inactivité."""
    df = clean_snapshot(load_snapshot(city, date))
    snap = pd.Timestamp(date)
    df["has_price"] = df["price"].notna()
    df["days_since_last_review"] = (snap - df["last_review"]).dt.days
    profile = df.groupby("has_price").agg(
        listings=("id", "size"),
        no_availability_365=("availability_365", lambda s: (s == 0).mean()),
        no_review=("number_of_reviews", lambda s: (s == 0).mean()),
        last_review_over_1y=("days_since_last_review", lambda s: (s > 365).mean()),
        median_days_since_last_review=("days_since_last_review", "median"),
    )
    profile.insert(0, "city", city)
    profile.insert(1, "snapshot_date", date)
    return profile.reset_index()


def quote_consistency(city: str, date: str) -> dict:
    """Vérifie que price = total du devis / nombre de nuits (colonnes lues pour l'audit seulement)."""
    df = pd.read_csv(
        raw_path(city, date), dtype=str,
        usecols=lambda c: c in ("price", "minimum_nights") or c.startswith("price_quote"),
    )
    df = df[df["price"].notna() & df["price_quote_raw"].notna()]
    price = parse_price(df["price"])
    total = pd.to_numeric(df["price_quote_total_price"], errors="coerce")
    nights = (pd.to_datetime(df["price_quote_checkout_date"])
              - pd.to_datetime(df["price_quote_checkin_date"])).dt.days
    quotes = [json.loads(r)["quote"] for r in df["price_quote_raw"]]

    def share_with(key: str) -> float:
        return float(np.mean([q.get(key) not in (None, "", "0", "0.00") for q in quotes]))

    return {
        "city": city, "snapshot_date": date, "listings": len(df),
        "price_equals_total_per_night": round(float(np.mean(abs(price - total / nights) < 0.02)), 3),
        "nights_equal_minimum_nights": round(
            float(np.mean(nights == pd.to_numeric(df["minimum_nights"], errors="coerce"))), 3),
        "median_nights": float(nights.median()),
        "with_discount": round(share_with("discount_amount"), 3),
        "with_cleaning_fee": round(share_with("cleaning_fee"), 3),
        "with_service_fee": round(share_with("service_fee"), 3),
    }
