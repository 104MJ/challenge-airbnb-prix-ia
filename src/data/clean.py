"""Nettoyage des extractions et construction du dataset final (parquet).

Usage :
    python -m src.data.clean                                    # dataset complet
    python -m src.data.clean --city lyon --date 2026-12-03 \
        --output data/processed/sample_lyon.parquet             # échantillon
"""

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.data.load import iter_snapshots, load_snapshot

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Périodes de définition du prix (voir docs/CONTRAT_DONNEES.md, section 2).
TRANSITION_START = pd.Timestamp("2025-12-01")
RECENT_START = pd.Timestamp("2026-03-01")

PRICE_MIN = 10.0
# Plafonds fixés après examen des distributions : au-delà, ce sont des erreurs de saisie
# (jusqu'à 100 666 € la nuit). Paris garde une marge plus large pour les logements de luxe.
PRICE_MAX_BY_CITY = {"bordeaux": 2000.0, "lyon": 2000.0, "pays-basque": 3000.0, "paris": 8000.0}
LONG_STAY_NIGHTS = 30

BOOL_COLUMNS = [
    "instant_bookable", "host_is_superhost", "host_identity_verified",
    "host_has_profile_pic", "has_availability",
]
RATE_COLUMNS = ["host_response_rate", "host_acceptance_rate"]
DATE_COLUMNS = ["last_scraped", "host_since", "first_review", "last_review"]
FLOAT_COLUMNS = [
    "latitude", "longitude", "bedrooms", "beds", "review_scores_rating",
    "review_scores_accuracy", "review_scores_cleanliness", "review_scores_checkin",
    "review_scores_communication", "review_scores_location", "review_scores_value",
    "reviews_per_month",
]
INT_COLUMNS = [
    "accommodates", "minimum_nights", "maximum_nights", "host_listings_count",
    "host_total_listings_count", "calculated_host_listings_count", "availability_30",
    "availability_60", "availability_90", "availability_365", "number_of_reviews",
    "number_of_reviews_ltm",
]
TEXT_COLUMNS = ["city", "price_period", "neighbourhood", "property_type", "room_type"]

OUTPUT_COLUMNS = (
    ["id", "city", "snapshot_date", "last_scraped", "price_period", "price",
     "latitude", "longitude", "neighbourhood", "property_type", "room_type",
     "accommodates", "bedrooms", "beds", "bathrooms", "bathrooms_shared", "amenities",
     "minimum_nights", "maximum_nights", "long_stay"]
    + [c for c in BOOL_COLUMNS + RATE_COLUMNS if c != "has_availability"]
    + ["host_since", "host_listings_count", "host_total_listings_count",
       "calculated_host_listings_count", "has_availability", "availability_30",
       "availability_60", "availability_90", "availability_365", "number_of_reviews",
       "number_of_reviews_ltm", "first_review", "last_review", "review_scores_rating",
       "review_scores_accuracy", "review_scores_cleanliness", "review_scores_checkin",
       "review_scores_communication", "review_scores_location", "review_scores_value",
       "reviews_per_month"]
)


def _arrow_type(col: str) -> pa.DataType:
    """Type parquet de chaque colonne de sortie."""
    if col == "id":
        return pa.int64()
    if col == "amenities":
        return pa.list_(pa.string())
    if col in ("snapshot_date", *DATE_COLUMNS):
        return pa.timestamp("us")
    if col in ("bathrooms_shared", "long_stay", *BOOL_COLUMNS):
        return pa.bool_()
    if col in INT_COLUMNS:
        return pa.int64()
    if col in TEXT_COLUMNS:
        return pa.string()
    return pa.float64()


SCHEMA = pa.schema([(c, _arrow_type(c)) for c in OUTPUT_COLUMNS])


def parse_price(s: pd.Series) -> pd.Series:
    """'$1,234.00' -> 1234.0. Montants en euros malgré le symbole $ : pas de conversion."""
    return pd.to_numeric(s.str.replace(r"[$,]", "", regex=True), errors="coerce")


def parse_bool(s: pd.Series) -> pd.Series:
    """'t' / 'f' -> booléen nullable."""
    return s.map({"t": True, "f": False}).astype("boolean")


def parse_rate(s: pd.Series) -> pd.Series:
    """'95%' -> 0.95."""
    return pd.to_numeric(s.str.rstrip("%"), errors="coerce") / 100


_BATH_NUMBER = re.compile(r"^(\d+(?:\.\d+)?)")


def parse_bathroom_text(text) -> tuple[float, bool | None]:
    """'1.5 shared baths' -> (1.5, True). Gère half-bath, 'dedicated bathroom', 'no bathroom'."""
    if not isinstance(text, str):
        return np.nan, None
    t = text.lower()
    shared = "shared" in t
    match = _BATH_NUMBER.match(t)
    if match:
        return float(match.group(1)), shared
    if "half" in t:
        return 0.5, shared
    if t.startswith("no "):
        return 0.0, None
    if "bath" in t:
        return 1.0, shared
    return np.nan, None


def parse_amenities(text) -> list[str]:
    """Liste JSON (format actuel) ou '{Wifi,"Cable TV"}' (format 2020) -> liste de chaînes."""
    if not isinstance(text, str) or not text:
        return []
    if text.startswith("["):
        return json.loads(text)
    inner = text.strip("{}")
    if not inner:
        return []
    return [a for a in next(csv.reader([inner])) if a]


def price_period(snapshot_date: pd.Timestamp) -> str:
    """Période de définition du prix pour une date d'extraction."""
    if snapshot_date >= RECENT_START:
        return "depuis_2026_03"
    if snapshot_date >= TRANSITION_START:
        return "transition"
    return "avant_2026"


def clean_snapshot(raw: pd.DataFrame) -> pd.DataFrame:
    """Convertit une extraction brute (tout en texte) vers les types du contrat. Ne retire aucune ligne."""
    df = pd.DataFrame(index=raw.index)
    df["id"] = pd.to_numeric(raw["id"], errors="coerce").astype("Int64")
    df["city"] = raw["city"]
    df["snapshot_date"] = raw["snapshot_date"]
    df["price_period"] = raw["snapshot_date"].map(price_period)
    df["price"] = parse_price(raw["price"])
    df["neighbourhood"] = raw["neighbourhood_cleansed"]
    df["property_type"] = raw["property_type"]
    df["room_type"] = raw["room_type"]

    for col in FLOAT_COLUMNS:
        df[col] = pd.to_numeric(raw[col], errors="coerce")
    for col in INT_COLUMNS:
        df[col] = pd.to_numeric(raw[col], errors="coerce").round().astype("Int64")
    for col in BOOL_COLUMNS:
        df[col] = parse_bool(raw[col])
    for col in RATE_COLUMNS:
        df[col] = parse_rate(raw[col])
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(raw[col], errors="coerce")

    parsed = raw["bathrooms_text"].map(parse_bathroom_text)
    df["bathrooms"] = parsed.map(lambda x: x[0]).astype(float)
    df["bathrooms_shared"] = parsed.map(lambda x: x[1]).astype("boolean")
    # Fichiers de 2020 sans bathrooms_text : le nombre est dans la colonne numérique.
    df["bathrooms"] = df["bathrooms"].fillna(pd.to_numeric(raw["bathrooms"], errors="coerce"))

    df["amenities"] = raw["amenities"].map(parse_amenities)
    df["long_stay"] = (df["minimum_nights"] >= LONG_STAY_NIGHTS).astype("boolean")
    return df[OUTPUT_COLUMNS]


def quality_rules(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Règles de retrait, dans l'ordre d'application. Chaque masque vaut True pour les lignes à retirer."""
    price_max = df["city"].map(PRICE_MAX_BY_CITY)
    return {
        "prix manquant": df["price"].isna(),
        "id manquant": df["id"].isna(),
        "capacité nulle ou manquante": df["accommodates"].fillna(0) <= 0,
        f"prix < {PRICE_MIN:.0f} €": df["price"] < PRICE_MIN,
        "prix > plafond de la ville": df["price"] > price_max,
    }


def apply_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Applique les règles une à une et compte les lignes retirées par chacune."""
    report = []
    for rule, mask in quality_rules(df).items():
        mask = mask.fillna(False).reindex(df.index, fill_value=False)
        report.append({"rule": rule, "rows_removed": int(mask.sum())})
        df = df[~mask]
    return df, report


def to_table(df: pd.DataFrame) -> pa.Table:
    """DataFrame -> table arrow au schéma fixe (identique pour toutes les extractions)."""
    return pa.Table.from_pandas(df, schema=SCHEMA, preserve_index=False)


def build_dataset(output: Path, city: str | None = None, date: str | None = None) -> pd.DataFrame:
    """Nettoie chaque extraction, l'ajoute au parquet de sortie et renvoie le rapport de nettoyage."""
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with pq.ParquetWriter(output, SCHEMA) as writer:
        for name, snap in iter_snapshots(city):
            if date and snap != date:
                continue
            raw = load_snapshot(name, snap)
            df = clean_snapshot(raw)
            base = {"city": name, "snapshot_date": snap, "price_period": price_period(pd.Timestamp(snap))}
            rows.append({**base, "rule": "lignes brutes", "rows_removed": 0, "rows": len(df)})
            df, report = apply_rules(df)
            rows += [{**base, **r} for r in report]
            rows.append({**base, "rule": "lignes gardées", "rows_removed": 0, "rows": len(df)})
            if len(df):
                writer.write_table(to_table(df))
            print(f"{name} {snap} : {len(raw)} lignes brutes, {len(df)} gardées", flush=True)
    report = pd.DataFrame(rows)
    report.to_csv(output.with_name(output.stem + "_report.csv"), index=False)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit le dataset nettoyé.")
    parser.add_argument("--city", help="une seule ville")
    parser.add_argument("--date", help="une seule date d'extraction (YYYY-MM-DD)")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "listings_clean.parquet")
    args = parser.parse_args()
    report = build_dataset(args.output, args.city, args.date)
    # Lignes brutes et gardées : colonne rows ; règles : colonne rows_removed.
    count = report["rows"].fillna(report["rows_removed"])
    print(count.groupby(report["rule"], sort=False).sum().astype(int).to_string())


if __name__ == "__main__":
    main()
