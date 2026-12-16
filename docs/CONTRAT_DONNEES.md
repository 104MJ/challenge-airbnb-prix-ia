# Contrat de données (proposition, à valider en équipe)

## 1. Dataset nettoyé

Fichier : `data/processed/listings_clean.parquet` (une ligne par annonce et par date d'extraction).

| Colonne | Type | Unité / valeurs | Source |
|---|---|---|---|
| id | int64 | identifiant du logement | `id` |
| city | str | bordeaux, lyon, paris, pays-basque | dossier |
| snapshot_date | date | date du dossier Inside Airbnb | dossier |
| last_scraped | date | date réelle d'extraction | `last_scraped` |
| price | float | euros par nuit (cible) | `price` sans le symbole $ |
| latitude, longitude | float | degrés | idem |
| neighbourhood | str | quartier | `neighbourhood_cleansed` |
| property_type | str | | idem |
| room_type | str | Entire home/apt, Private room, Shared room, Hotel room | idem |
| accommodates | int | personnes | idem |
| bedrooms | float | | idem |
| beds | float | | idem |
| bathrooms | float | | lu dans `bathrooms_text` |
| bathrooms_shared | bool | | lu dans `bathrooms_text` |
| amenities | list[str] | | `amenities` (JSON) |
| minimum_nights | int | nuits | idem |
| instant_bookable | bool | | `t` / `f` |

Colonnes « logement existant » (gardées pour la comparaison, interdites dans le modèle « nouveau logement ») : nombre et notes d'avis, disponibilités, ancienneté et statistiques de l'hôte.

Colonnes interdites partout (calculées à partir du prix) : `price_quote_*`, `estimated_revenue_l365d`.

## 2. Entrée de l'application

Un dictionnaire avec les colonnes de la section 1, sauf `id`, `price`, `snapshot_date` et `last_scraped`. Le mois de prédiction est le mois courant.

## 3. Sortie de l'application

`predicted_price` : float, euros par nuit.
