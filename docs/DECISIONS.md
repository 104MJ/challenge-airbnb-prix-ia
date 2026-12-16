# Journal des décisions

| Date | Décision | Options écartées | Raison | Auteur |
|---|---|---|---|---|
| 16/12/2026 | Métrique principale : MAE en euros. Compléments : erreur relative médiane, RMSE, R². | R² seul | La MAE se lit directement (« on se trompe de X € par nuit »). Les compléments permettent la comparaison avec d'autres groupes quelle que soit leur métrique. | Équipe |
| 16/12/2026 | Entraînement sur le log du prix, évaluation en euros. | Prix brut | Distribution très étirée (Lyon : médiane 110 €, max 2 665 €). Le log évite que quelques annonces chères dominent l'apprentissage. | Équipe |
| 16/12/2026 | Découpage groupé par `id` : 20 % des logements en test, mis de côté et utilisés une seule fois. Validation croisée groupée (5 plis) sur le reste. `random_state=42`. | Découpage aléatoire par ligne | Un logement présent à plusieurs dates ne doit pas être à la fois en entraînement et en test. | Équipe |
| 16/12/2026 | Progression : référence naïve, Ridge, LightGBM. Forêt aléatoire si le temps le permet. | Plus de familles de modèles | Rendu le 19/12 : on garde les étapes qui apportent le plus. | Équipe |
| 16/12/2026 | Modèle commun aux quatre villes, ville en variable, comparé à des modèles par ville. | | Bordeaux et le Pays Basque ont moins d'annonces et profitent des autres villes. À confirmer par la mesure. | Équipe |
| 16/12/2026 | ~~Données : dates publiées sur le site (12 derniers mois), sans demande d'archives.~~ Annulée le jour même : les archives sont déjà accessibles sur le serveur (voir ligne suivante). | | | Équipe |
| 16/12/2026 | Données : toutes les dates disponibles sur le serveur data.insideairbnb.com, soit 198 fichiers (Bordeaux 46 depuis 03/2023, Lyon 78 depuis 06/2020, Paris 14 depuis 11/2025, Pays Basque 60 depuis 01/2022). 1,5 Go compressés. | 12 derniers mois seulement ; demande d'archives (inutile : les fichiers sont déjà en ligne) | La consigne demande l'ensemble des dates. Le serveur conserve une extraction mensuelle depuis 2020 pour Lyon, bien au-delà de ce qu'affiche la page. Dates vérifiées fichier par fichier, de janvier 2015 à décembre 2026. | Danielle |
| 16/12/2026 | Le prix change de définition entre les extractions de novembre 2025 et de mars 2026 (même logement : +26 % à +36 % en médiane selon la ville, moins de 1 % de prix identiques, contre environ 30 % d'un mois sur l'autre en temps normal). Colonne `price_period` : `avant_2026` (jusqu'à novembre 2025), `transition` (décembre 2025 à février 2026 : aucun prix, exclues), `depuis_2026_03`. Toutes les dates restent dans le dataset. | Tout mélanger ; corriger les anciens prix par un coefficient fixe | Le prix à prédire est le prix affiché aujourd'hui. Mélanger tirerait les prédictions vers le bas. Un coefficient unique ne convient pas : selon le logement, l'écart va de +18 % à +55 % (quartiles). | Danielle, validé par MJ |
| 16/12/2026 | Découpage entraînement/test par `id` sur **toutes** les périodes, **avant** tout filtre de période. Les lignes anciennes d'un logement de test ne vont jamais en entraînement. Le test n'est évalué que sur ses lignes `depuis_2026_03`. | Découper après le filtre | Sinon un logement de test pourrait apparaître en entraînement via ses anciennes extractions : fuite d'information. | MJ |
| 16/12/2026 | Modèle de base entraîné sur `depuis_2026_03` seule (10 extractions par ville, 643 082 lignes avec prix, 99 386 logements distincts). Essai ensuite : ajouter `avant_2026` en entraînement, avec `price_period` en variable, comparé sur le même test. Gardé seulement si la MAE baisse. | | Mesurer plutôt que supposer. | Danielle, validé par MJ |
| 16/12/2026 | Retrait de `instant_bookable` du contrat de données. `host_since`, `host_response_rate`, `host_acceptance_rate`, `host_total_listings_count` gardées pour l'analyse descriptive, exclues du modèle. Perte attendue faible. | Les garder | Colonnes entièrement vides dans toutes les extractions depuis décembre 2025, donc dans presque toute la période d'entraînement. | Danielle, validé par MJ |
| 16/12/2026 | Application en Streamlit. | FastAPI + Vue, Django | Tout en Python, prête en une journée, compatible avec le délai. | Équipe |
| 16/12/2026 | Noms de variables et de fonctions en anglais, texte des notebooks et documentation en français. | Tout en français | Cohérence avec les bibliothèques utilisées. | Équipe |
| 16/12/2026 | Repo GitHub public, lien remis à l'enseignant au rendu. | | | Équipe |

## En attente

- Cas d'usage : modèle « nouveau logement » seul, ou aussi « logement existant » (avec avis et disponibilité).
- Stockage du modèle final : commit direct s'il est léger, sinon release GitHub.
- Déploiement de l'application en ligne ou démo locale.
