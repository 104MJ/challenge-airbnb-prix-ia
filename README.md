# Prédiction du prix d'une nuit AirBnB

Modèle qui estime le prix par nuit d'un logement AirBnB à Bordeaux, Lyon, Paris et au Pays Basque, à partir des données publiques d'Inside Airbnb. Cas d'usage : un hôte qui met un nouveau logement en ligne et cherche le bon prix.

## Résultats

Le modèle retenu, LightGBM, se trompe de **79,4 € par nuit en moyenne** sur 17 740 logements qu'il n'a jamais vus (test mis de côté dès le début, utilisé une seule fois).

| Modèle | MAE validation croisée (€) | MAE test (€) | Erreur relative médiane (test) | R² (test) |
|---|---|---|---|---|
| Référence naïve (médiane ville x type) | 141,1 | 143,9 | 39 % | -0,01 |
| KNN (k = 120) | 96,6 | | | |
| Lasso | 96,2 | | | |
| Ridge | 96,0 | 98,0 | 24 % | 0,29 |
| Forêt aléatoire allégée (application) | 90,3 | 89,7 | 22 % | 0,49 |
| Forêt aléatoire | 86,4 | | | |
| **LightGBM réglé** | **80,5** | **79,4** | **19 %** | **0,67** |

Seuls les modèles de l'application et la référence naïve sont notés sur le test. Par ville, pour LightGBM :

| | Bordeaux | Lyon | Paris | Pays Basque |
|---|---|---|---|---|
| MAE test (€) | 32,8 | 34,3 | 97,6 | 58,8 |
| R² (test) | 0,74 | 0,61 | 0,65 | 0,76 |

Protocole : extractions de mars à décembre 2026, séjours de moins de 30 nuits minimum, découpage par logement (un même logement n'est jamais à la fois en entraînement et en test), validation croisée groupée à 5 plis.

![Erreur finale par ville](reports/figures/07_test_par_ville.png)

## Installation

Python 3.12.

```
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## Application

```
streamlit run app/app.py
```

Les modèles entraînés sont dans `models/` : l'application fonctionne dès l'installation, sans télécharger les données. Elle affiche le prix estimé par trois modèles, avec l'erreur moyenne de chacun dans la ville choisie. Avec les seules informations du formulaire, l'erreur toutes villes est d'environ 88 € au lieu de 79 € pour une annonce complète (notebook 08).

## Refaire toute la démarche

1. `python -m src.data.download` : télécharge les 198 extractions de `config/sources.yaml` (1,6 Go).
2. `python -m src.data.clean` : construit `data/processed/listings_clean.parquet`.
3. Notebooks de `notebooks/`, dans l'ordre de leur numéro :

| Notebook | Contenu |
|---|---|
| 01 | Collecte des extractions |
| 02 | Nettoyage et audit des fuites d'information |
| 03 | Analyse descriptive |
| 04 | Création des variables |
| 05 | Comparaison des modèles |
| 06 | Réglage de LightGBM |
| 07 | Importance des variables et évaluation finale sur le test |
| 08 | Modèles de l'application |

4. `python -m src.models.train` : réentraîne et exporte les modèles de l'application. À lancer avant la section 7 du notebook 07 si on repart de zéro.

## Structure

- `config/` : villes, dates et URLs des données.
- `src/` : code réutilisé par les notebooks et l'application.
- `notebooks/` : démarche pas à pas.
- `app/` : application Streamlit.
- `models/` : modèles entraînés et informations pour le formulaire.
- `reports/` : tableaux de scores et graphiques.
- `docs/` : décisions, contrat de données, glossaire.

## Présentation

Les slides de la présentation sont dans [docs/slides.pdf](docs/slides.pdf).

## Équipe

Aya, Danielle, Jacqueline Mapenzi.
