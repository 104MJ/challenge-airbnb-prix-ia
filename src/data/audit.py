"""Audit des colonnes brutes : peut-on les utiliser pour prédire le prix d'un nouveau logement ?

Question posée pour chaque colonne : « cette information existe-t-elle au moment où l'hôte
crée son annonce, sans connaître le prix ? »
"""

from pathlib import Path

import pandas as pd

TARGET = "cible"
ALLOWED = "autorisée (nouveau logement)"
EXISTING = "logement existant seulement"
FORBIDDEN = "interdite (fuite d'information)"
UNUSED = "non utilisée"

# (statut, raison, colonnes). L'ordre n'a pas d'importance : une colonne n'apparaît qu'une fois.
AUDIT_RULES = [
    (TARGET, "Prix par nuit à prédire.", ["price"]),
    (FORBIDDEN, "Devis Airbnb : price = total du devis / nombre de nuits.",
     ["price_quote_checkin_date", "price_quote_checkout_date", "price_quote_total_price",
      "price_quote_price_per_night", "price_quote_raw"]),
    (FORBIDDEN, "Revenu estimé = prix x nuits occupées.", ["estimated_revenue_l365d"]),
    (FORBIDDEN, "Autres tarifs du même logement (semaine, mois, frais) : contiennent le prix. "
                "Présentes seulement en 2020.",
     ["weekly_price", "monthly_price", "cleaning_fee", "security_deposit", "extra_people"]),
    (ALLOWED, "Localisation, connue à la création.",
     ["latitude", "longitude", "neighbourhood_cleansed"]),
    (ALLOWED, "Caractéristiques du logement, saisies par l'hôte à la création.",
     ["property_type", "room_type", "accommodates", "bathrooms", "bathrooms_text",
      "bedrooms", "beds", "amenities"]),
    (ALLOWED, "Règle de séjour fixée par l'hôte.", ["minimum_nights", "maximum_nights"]),
    (ALLOWED, "Texte de l'annonce, connu à la création. Non exploité pour l'instant (temps).",
     ["name", "description", "neighborhood_overview"]),
    (EXISTING, "Avis : n'existent pas pour un nouveau logement.",
     ["number_of_reviews", "number_of_reviews_ltm", "number_of_reviews_l30d",
      "number_of_reviews_ly", "first_review", "last_review", "review_scores_rating",
      "review_scores_accuracy", "review_scores_cleanliness", "review_scores_checkin",
      "review_scores_communication", "review_scores_location", "review_scores_value",
      "reviews_per_month"]),
    (EXISTING, "Disponibilités et occupation : résultent des réservations, elles-mêmes liées au "
               "prix. À utiliser avec prudence, même pour un logement existant.",
     ["has_availability", "availability_30", "availability_60", "availability_90",
      "availability_365", "availability_eoy", "estimated_occupancy_l365d"]),
    (EXISTING, "Profil et historique de l'hôte : absents pour un nouvel hôte, et plusieurs "
               "colonnes sont vides depuis décembre 2025.",
     ["host_since", "host_is_superhost", "host_listings_count", "host_total_listings_count",
      "host_response_time", "host_response_rate", "host_acceptance_rate",
      "host_identity_verified", "host_has_profile_pic", "host_verifications",
      "calculated_host_listings_count", "calculated_host_listings_count_entire_homes",
      "calculated_host_listings_count_private_rooms",
      "calculated_host_listings_count_shared_rooms", "hosts_time_as_user_years",
      "hosts_time_as_user_months", "hosts_time_as_host_years", "hosts_time_as_host_months",
      "instant_bookable"]),
    (UNUSED, "Identifiant, lien ou métadonnée d'extraction : aucune information sur le logement.",
     ["id", "listing_url", "scrape_id", "last_scraped", "source", "picture_url", "host_id",
      "host_url", "host_name", "host_thumbnail_url", "host_picture_url", "host_profile_id",
      "host_profile_url", "calendar_last_scraped", "calendar_updated", "thumbnail_url",
      "medium_url", "xl_picture_url", "license"]),
    (UNUSED, "Localisation redondante avec latitude, longitude et quartier, ou vide.",
     ["neighbourhood", "neighbourhood_group_cleansed", "host_location", "host_neighbourhood",
      "street", "city", "state", "zipcode", "market", "smart_location", "country_code",
      "country", "is_location_exact"]),
    (UNUSED, "Variantes calculées sur le calendrier, redondantes avec minimum_nights et "
             "maximum_nights.",
     ["minimum_minimum_nights", "maximum_minimum_nights", "minimum_maximum_nights",
      "maximum_maximum_nights", "minimum_nights_avg_ntm", "maximum_nights_avg_ntm"]),
    (UNUSED, "Texte libre de l'hôte, présent seulement en 2020 ou hors sujet.",
     ["host_about", "summary", "space", "notes", "transit", "access", "interaction",
      "house_rules"]),
    (UNUSED, "Présentes seulement dans les 2 extractions de 2020 (ancien format).",
     ["experiences_offered", "bed_type", "square_feet", "guests_included", "requires_license",
      "jurisdiction_names", "is_business_travel_ready", "cancellation_policy",
      "require_guest_profile_picture", "require_guest_phone_verification"]),
]


def column_status() -> dict[str, tuple[str, str]]:
    """Dictionnaire colonne -> (statut, raison). Échoue si une colonne est classée deux fois."""
    status = {}
    for label, reason, columns in AUDIT_RULES:
        for col in columns:
            if col in status:
                raise ValueError(f"Colonne classée deux fois : {col}")
            status[col] = (label, reason)
    return status


def audit_table(raw_files: list[Path]) -> pd.DataFrame:
    """Tableau d'audit de toutes les colonnes vues dans les fichiers bruts, avec leur présence."""
    presence: dict[str, int] = {}
    for f in raw_files:
        for col in pd.read_csv(f, nrows=0).columns:
            presence[col] = presence.get(col, 0) + 1
    status = column_status()
    rows = [
        {"column": col, "status": status.get(col, ("à classer", ""))[0],
         "reason": status.get(col, ("", "colonne nouvelle, non auditée"))[1],
         "files": n, "share_files": round(n / len(raw_files), 2)}
        for col, n in presence.items()
    ]
    return pd.DataFrame(rows).sort_values(["status", "column"]).reset_index(drop=True)
