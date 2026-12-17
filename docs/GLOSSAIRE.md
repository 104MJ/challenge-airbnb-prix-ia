# Glossaire

- **MAE (erreur absolue moyenne)** : écart moyen, en euros, entre le prix prédit et le prix affiché. Une MAE de 30 € veut dire qu'on se trompe en moyenne de 30 € par nuit.
- **Log du prix** : on apprend sur log(prix) pour que les prix très élevés pèsent moins, puis on revient en euros avec l'exponentielle.
- **Validation croisée groupée** : on découpe les données en plis en gardant toutes les copies d'un même logement dans le même pli.
- **Fuite d'information** : une variable qui contient déjà la réponse (par exemple un revenu calculé avec le prix) et donne un score faussement bon.
- **Rupture de série** : changement de méthode de mesure au cours du temps. Ici, le prix d'un même logement lyonnais passe d'environ 80 € à 109 € entre novembre 2025 et mars 2026 sans que l'annonce change : les deux périodes ne mesurent pas le même prix.
- **Devis (price quote)** : prix calculé par Airbnb pour un séjour précis (dates d'arrivée et de départ). Depuis mars 2026, `price` est le prix par nuit d'un tel devis.
