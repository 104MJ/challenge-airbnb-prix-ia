# Contrat de données

Version du 16/12/2026, validée par Danielle (données) et MJ (modélisation).

## 1. Dataset nettoyé

Fichier : `data/processed/listings_clean.parquet`, une ligne par annonce et par date d'extraction. Toutes les dates disponibles y figurent (198 extractions, voir `config/sources.yaml`).

| Colonne | Type | Unité / valeurs | Source |
|---|---|---|---|
| id | int64 | identifiant du logement | `id` |
| city | str | bordeaux, lyon, paris, pays-basque | dossier |
| snapshot_date | date | date du dossier Inside Airbnb | dossier |
| last_scraped | date | date réelle d'extraction | `last_scraped` |
| price_period | str | `avant_2026`, `transition`, `depuis_2026_03` (section 2) | calculée depuis `snapshot_date` |
| price | float | euros par nuit (cible), voir section 2 | `price` sans « $ » ni virgules |
| latitude, longitude | float | degrés | idem |
| neighbourhood | str | quartier | `neighbourhood_cleansed` |
| property_type | str | | idem |
| room_type | str | Entire home/apt, Private room, Shared room, Hotel room | idem |
| accommodates | int | personnes | idem |
| bedrooms | float | | idem |
| beds | float | | idem |
| bathrooms | float | | lu dans `bathrooms_text` ; à défaut (Lyon, juin et juillet 2020), `bathrooms` |
| bathrooms_shared | bool | | lu dans `bathrooms_text` |
| amenities | list[str] | | `amenities` (liste JSON, ou ancien format `{...}` en 2020) |
| minimum_nights | int | nuits | idem |
| long_stay | bool | `minimum_nights` >= 30 : prix au mois ramené à la nuit (section 2) | calculée |

`instant_bookable` est retiré : la colonne est vide dans toutes les extractions depuis décembre 2025.

Le parquet contient aussi les colonnes de la section 3 (hôte, avis, disponibilités), typées, pour l'analyse et la comparaison.

Règles de retrait appliquées (dans cet ordre, nombre de lignes retirées par règle, par ville et par date, dans `data/processed/listings_clean_report.csv`) :
1. prix manquant ;
2. `id` manquant ;
3. capacité (`accommodates`) nulle ou manquante ;
4. prix inférieur à 10 € ;
5. prix supérieur au plafond de la ville : 2 000 € (Bordeaux, Lyon), 3 000 € (Pays Basque), 8 000 € (Paris).

Les annonces `long_stay` sont gardées et marquées : leur exclusion éventuelle se décide en modélisation.

## 2. Ce que mesure `price` selon la période

| `price_period` | Extractions | Ce que vaut `price` | Usage |
|---|---|---|---|
| `avant_2026` | jusqu'à novembre 2025 | prix par nuit de l'annonce, ancienne définition | essai en entraînement seulement (voir `DECISIONS.md`) |
| `transition` | décembre 2025 à février 2026 | vide dans toutes les villes | exclues de l'entraînement et du test |
| `depuis_2026_03` | mars 2026 et après | prix par nuit d'un devis Airbnb pour un séjour réel | entraînement et test |

Depuis mars 2026, `price` est exactement le total du devis (`price_quote_total_price`) divisé par le nombre de nuits du devis (99 à 100 % des annonces, vérifié sur les 4 villes). Le devis porte sur un séjour dont la durée est le nombre minimum de nuits de l'annonce (83 à 89 % des cas, médiane 2 nuits), avec une arrivée en général dans les jours qui suivent l'extraction (médiane 8 jours à Paris). Conséquences :
- les remises sont déduites (semaine, mois, offre spéciale) : environ 15 à 20 % des devis en ont une ;
- les frais de ménage et de service n'apparaissent jamais séparément dans le devis, et les taxes ne s'ajoutent pas au total ;
- pour une annonce dont le minimum est de 30 nuits ou plus, `price` est un tarif mensuel remisé ramené à la nuit.

Pour un même logement, le prix `depuis_2026_03` est supérieur de 26 à 36 % (médiane selon la ville) au prix `avant_2026`.

## 3. Colonnes hors modèle « nouveau logement »

- **Logement existant** (gardées pour l'analyse et la comparaison) : nombre et notes d'avis, dates du premier et du dernier avis, disponibilités, `has_availability`.
- **Hôte** : `host_is_superhost`, `host_listings_count`, `calculated_host_listings_count`, `host_identity_verified`, `host_has_profile_pic`. Statut à fixer dans l'audit des fuites (notebook 02).
- **Analyse descriptive seulement** (vides depuis décembre 2025) : `host_since`, `host_response_rate`, `host_acceptance_rate`, `host_total_listings_count`, `instant_bookable`.
- **Interdites partout** (calculées à partir du prix, jamais chargées) : `price_quote_*`, `estimated_revenue_l365d`.

## 4. Entrée de l'application

L'application appelle `src.models.predict.predict_price(listing)`. `listing` est un dictionnaire avec les colonnes de la section 1, sauf `id`, `price`, `price_period`, `last_scraped` et `long_stay`. La période est `depuis_2026_03`.

La fonction complète les champs absents :
- `snapshot_date` : date du jour (le modèle en tire le mois) ;
- `latitude` et `longitude` : centre du quartier (listes dans `models/metadata.json`).

`minimum_nights` doit être inférieur à 30 : au-delà, la fonction refuse la demande (hors périmètre).

## 5. Sortie de l'application

`predicted_price` : float, euros par nuit, au sens de la période `depuis_2026_03`.
