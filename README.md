# Prédiction du prix d'une nuit AirBnB

Modèle qui estime le prix par nuit d'un logement AirBnB à Bordeaux, Lyon, Paris et au Pays Basque, à partir des données publiques d'Inside Airbnb. Cas d'usage : un hôte qui met un nouveau logement en ligne et cherche le bon prix.

## Résultats

| Modèle | MAE (€) | Erreur relative médiane | R² | Validation |
|---|---|---|---|---|
| Référence naïve (médiane ville x type) | à venir | | | |
| Ridge (log du prix) | à venir | | | |
| LightGBM (log du prix) | à venir | | | |

## Installation

Python 3.12.

```
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## Ordre d'exécution

1. `python -m src.data.download` : télécharge les fichiers listés dans `config/sources.yaml`.
2. Notebooks de `notebooks/`, dans l'ordre de leur numéro.

## Application

```
streamlit run app/app.py
```

## Structure

- `config/` : villes, dates et URLs des données.
- `src/` : code réutilisé par les notebooks et l'application.
- `notebooks/` : démarche pas à pas.
- `app/` : application Streamlit.
- `models/` : modèle entraîné.
- `docs/` : décisions, contrat de données, glossaire.

## Équipe

Aya, Danielle, Jacqueline Mapenzi.
