# Journal des décisions

| Date | Décision | Options écartées | Raison | Auteur |
|---|---|---|---|---|
| 16/12/2026 | Métrique principale : MAE en euros. Compléments : erreur relative médiane, RMSE, R². | R² seul | La MAE se lit directement (« on se trompe de X € par nuit »). Les compléments permettent la comparaison avec d'autres groupes quelle que soit leur métrique. | Équipe |
| 16/12/2026 | Entraînement sur le log du prix, évaluation en euros. | Prix brut | Distribution très étirée (Lyon : médiane 110 €, max 2 665 €). Le log évite que quelques annonces chères dominent l'apprentissage. | Équipe |
| 16/12/2026 | Découpage groupé par `id` : 20 % des logements en test, mis de côté et utilisés une seule fois. Validation croisée groupée (5 plis) sur le reste. `random_state=42`. | Découpage aléatoire par ligne | Un logement présent à plusieurs dates ne doit pas être à la fois en entraînement et en test. | Équipe |
| 16/12/2026 | Progression : référence naïve, Ridge, LightGBM. Forêt aléatoire si le temps le permet. | Plus de familles de modèles | Rendu le 19/12 : on garde les étapes qui apportent le plus. | Équipe |
| 16/12/2026 | Modèle commun aux quatre villes, ville en variable, comparé à des modèles par ville. | | Bordeaux et le Pays Basque ont moins d'annonces et profitent des autres villes. À confirmer par la mesure. | Équipe |
| 16/12/2026 | ~~Données : dates publiées sur le site (12 derniers mois).~~ Remplacée par la ligne suivante. | Demande d'archives | Le délai de réponse d'Inside Airbnb dépasse la date de rendu. | Équipe |
| 16/12/2026 | Données : toutes les dates disponibles sur le serveur data.insideairbnb.com, soit 198 fichiers (Bordeaux 46 depuis 03/2023, Lyon 78 depuis 06/2020, Paris 14 depuis 11/2025, Pays Basque 60 depuis 01/2022). Environ 1,9 Go compressés. | 12 derniers mois seulement ; demande d'archives | La consigne demande l'ensemble des dates. Le serveur conserve une extraction mensuelle bien au-delà de ce qu'affiche la page, sans demande d'archives. Dates vérifiées fichier par fichier. | Danielle |
| 16/12/2026 | Application en Streamlit. | FastAPI + Vue, Django | Tout en Python, prête en une journée, compatible avec le délai. | Équipe |
| 16/12/2026 | Noms de variables et de fonctions en anglais, texte des notebooks et documentation en français. | Tout en français | Cohérence avec les bibliothèques utilisées. | Équipe |
| 16/12/2026 | Repo GitHub public, lien remis à l'enseignant au rendu. | | | Équipe |

## En attente

- Cas d'usage : modèle « nouveau logement » seul, ou aussi « logement existant » (avec avis et disponibilité).
- Stockage du modèle final : commit direct s'il est léger, sinon release GitHub.
- Déploiement de l'application en ligne ou démo locale.
