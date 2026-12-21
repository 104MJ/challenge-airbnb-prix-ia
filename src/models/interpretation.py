"""Interprétation du modèle : essais de variables, importance, effets de Ridge, analyse des erreurs."""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from src.features.build import CATEGORICAL_FEATURES, ListingFeatures
from src.models.data import INPUT_COLUMNS
from src.models.evaluate import RANDOM_STATE, metrics_by
from src.models.pipelines import COUNT_FEATURES, OTHER_NUMERIC, CategoryDtypes

# Réglages retenus au notebook 06 ; le nombre d'arbres est fixé par arrêt anticipé.
TUNED_PARAMS = dict(learning_rate=0.05, num_leaves=255, min_child_samples=50, subsample=0.8, subsample_freq=1,
                    colsample_bytree=0.5, random_state=RANDOM_STATE, verbose=-1, n_estimators=6000)

# Colonnes mélangées ensemble : les mélanger une par une laisserait l'information dans les autres.
IMPORTANCE_GROUPS = {
    "Localisation (ville, quartier, position)": ["city", "neighbourhood", "latitude", "longitude"],
    "Taille (voyageurs, chambres, lits, salles de bain)": ["accommodates", "bedrooms", "beds", "bathrooms"],
    "Équipements": ["amenities"],
    "Type de bien et de location": ["property_type", "room_type"],
    "Mois": ["snapshot_date"],
    "Nuits minimum": ["minimum_nights"],
    "Salle de bain partagée": ["bathrooms_shared"],
}


def feature_tables(fit_rows: pd.DataFrame, valid_rows: pd.DataFrame, extra_columns=(),
                   top_amenities: int = 200) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variables du modèle pour l'entraînement et la validation, plus des colonnes numériques à l'essai."""
    features = ListingFeatures(top_amenities=top_amenities).fit(fit_rows[INPUT_COLUMNS])
    tables = []
    for rows in (fit_rows, valid_rows):
        table = features.transform(rows[INPUT_COLUMNS])
        for col in extra_columns:
            table[col] = pd.to_numeric(rows[col], errors="coerce").astype(float)
        tables.append(table.rename(columns=dict(zip(features.amenity_columns(), features.amenities_))))
    return tables[0], tables[1]


def fit_and_score(fit_x, fit_rows, valid_x, valid_rows, **params):
    """Entraîne LightGBM (arrêt anticipé, comme au notebook 06) ; renvoie le modèle et ses scores par ville."""
    # LightGBM refuse certains caractères des libellés d'équipements : on numérote les colonnes.
    names = {c: f"f{i}" for i, c in enumerate(fit_x.columns)}
    text = [names[c] for c in fit_x.columns if c in CATEGORICAL_FEATURES + ["season"]]
    encoder = CategoryDtypes(text).fit(fit_x.rename(columns=names))
    model = lgb.LGBMRegressor(**{**TUNED_PARAMS, **params})
    model.fit(encoder.transform(fit_x.rename(columns=names)), np.log(fit_rows["price"]),
              eval_X=encoder.transform(valid_x.rename(columns=names)), eval_y=np.log(valid_rows["price"]),
              eval_metric="l1", callbacks=[lgb.early_stopping(100, verbose=False)])
    preds = np.exp(model.predict(encoder.transform(valid_x.rename(columns=names))))
    return model, metrics_by(valid_rows["price"], preds, valid_rows["city"])


def score_line(scores: pd.DataFrame) -> dict:
    """Une ligne de tableau : MAE toutes villes et par ville, R²."""
    labels = {"all": "Toutes villes", "bordeaux": "Bordeaux", "lyon": "Lyon", "paris": "Paris",
              "pays-basque": "Pays Basque"}
    return {**{label: scores.loc[key, "mae_eur"] for key, label in labels.items()}, "R²": scores.loc["all", "r2"]}


def permutation_table(model, rows: pd.DataFrame, n_repeats: int = 3) -> pd.DataFrame:
    """Hausse de la MAE quand on mélange au hasard un groupe de colonnes entre les annonces."""
    rng = np.random.default_rng(RANDOM_STATE)
    price = rows["price"].to_numpy()
    base = np.abs(model.predict(rows[INPUT_COLUMNS]) - price).mean()
    lines = {}
    for label, columns in IMPORTANCE_GROUPS.items():
        losses = []
        for _ in range(n_repeats):
            shuffled = rows[INPUT_COLUMNS].copy()
            order = rng.permutation(len(rows))
            for col in columns:
                shuffled[col] = rows[col].iloc[order].array
            losses.append(np.abs(model.predict(shuffled) - price).mean() - base)
        lines[label] = {"hausse de la MAE (€)": np.mean(losses), "écart-type (€)": np.std(losses)}
    return pd.DataFrame(lines).T.sort_values("hausse de la MAE (€)", ascending=False)


def season_table(rows: pd.DataFrame, threshold: float = 0.03) -> pd.DataFrame:
    """Saison de chaque mois par ville : prix du mois comparé au prix médian du même logement."""
    ratio = rows["price"] / rows.groupby("id")["price"].transform("median")
    month = pd.to_datetime(rows["snapshot_date"]).dt.month.rename("month")
    # Moyenne tronquée : beaucoup de logements gardent le même prix, la médiane vaudrait toujours 1.
    level = ratio.clip(0.5, 2).groupby([rows["city"], month]).mean().rename("ratio").reset_index()
    level["ratio"] /= level.groupby("city")["ratio"].transform("mean")
    level["season"] = np.select([level["ratio"] > 1 + threshold, level["ratio"] < 1 - threshold],
                                ["haute", "basse"], "normale")
    return level


def description_components(text: pd.Series, fit_ids, n_components: int = 40) -> pd.DataFrame:
    """Résumé numérique des descriptions (TF-IDF puis réduction), appris sur les logements d'entraînement."""
    tfidf = TfidfVectorizer(min_df=8, max_df=0.6, ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
    svd = TruncatedSVD(n_components, random_state=RANDOM_STATE)
    svd.fit(tfidf.fit_transform(text.loc[fit_ids]))
    return pd.DataFrame(svd.transform(tfidf.transform(text)), index=text.index,
                        columns=[f"texte_{i}" for i in range(n_components)])


def ridge_effects(model) -> pd.Series:
    """Effet de chaque variable de Ridge sur le prix, en %, toutes choses égales par ailleurs."""
    pipe = model.regressor_
    preprocess, coefs = pipe.named_steps["preprocess"], pipe.named_steps["model"].coef_
    categories = preprocess.named_transformers_["cat"].get_feature_names_out(CATEGORICAL_FEATURES)
    amenities = pipe.named_steps["features"].amenities_
    names = [f"log {c}" for c in COUNT_FEATURES] + OTHER_NUMERIC + list(categories) + list(amenities)
    effects = pd.Series(coefs, index=names)
    scaler = preprocess.named_transformers_["num"].named_steps["standardscaler"]
    effects[OTHER_NUMERIC] /= scaler.scale_  # retour à une unité réelle (1 km, 1 équipement)
    # Les tailles (en log standardisé) n'ont pas d'effet « par unité » : on ne les affiche pas.
    return ((np.exp(effects) - 1) * 100).drop([f"log {c}" for c in COUNT_FEATURES])


def mae_interval(rows: pd.DataFrame, preds, n_draws: int = 1000) -> tuple[float, float]:
    """Intervalle à 95 % de la MAE, en retirant au hasard des logements entiers (bootstrap par id)."""
    errors = pd.Series(np.abs(np.asarray(preds) - rows["price"].to_numpy()), index=rows["id"].to_numpy())
    per_listing = errors.groupby(level=0).agg(["sum", "size"]).to_numpy()
    rng = np.random.default_rng(RANDOM_STATE)
    draws = []
    for _ in range(n_draws):
        total, count = per_listing[rng.integers(0, len(per_listing), len(per_listing))].sum(axis=0)
        draws.append(total / count)
    return tuple(np.percentile(draws, [2.5, 97.5]))


def errors_by_price(rows: pd.DataFrame, preds) -> pd.DataFrame:
    """Erreur et biais par tranche de prix réel."""
    price = rows["price"].to_numpy()
    bands = pd.cut(price, [0, 75, 150, 300, 600, np.inf],
                   labels=["moins de 75 €", "75 à 150 €", "150 à 300 €", "300 à 600 €", "plus de 600 €"])
    frame = pd.DataFrame({"tranche": bands, "abs": np.abs(preds - price), "signed": preds - price,
                          "rel": np.abs(preds - price) / price})
    table = frame.groupby("tranche", observed=True).agg(
        lignes=("abs", "size"), mae=("abs", "mean"), biais=("signed", "mean"), erreur_relative=("rel", "median"))
    table["part_erreur"] = frame.groupby("tranche", observed=True)["abs"].sum() / frame["abs"].sum()
    return table
