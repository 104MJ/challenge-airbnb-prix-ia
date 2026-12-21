"""Application Streamlit : estime le prix par nuit d'un nouveau logement AirBnB.

Usage, depuis la racine du projet : streamlit run app/app.py
"""

import sys
from pathlib import Path

# Rend le dossier src/ importable quand Streamlit lance ce fichier directement.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import labels
from predictor import form_choices, predict_all


def read_listing(choices: dict) -> dict:
    """Affiche le formulaire et renvoie le logement au format attendu par predict_price."""
    limits = choices["limits"]

    st.subheader("Où se trouve le logement ?")
    left, right = st.columns(2)
    city = left.selectbox("Ville", list(labels.CITIES), format_func=labels.CITIES.get)
    city_choices = choices["cities"][city]
    neighbourhood = right.selectbox(
        "Quartier ou commune",
        sorted(city_choices["neighbourhoods"], key=labels.neighbourhood_label),
        format_func=labels.neighbourhood_label,
        help="Le modèle utilise la position du centre du quartier.",
    )

    st.subheader("Quel logement proposez-vous ?")
    left, right = st.columns(2)
    room_type = left.selectbox("Type de location", choices["room_types"], format_func=labels.ROOM_TYPES.get)
    property_types = [p for p in city_choices["property_types"] if labels.matches_room_type(p, room_type)]
    if not property_types:
        st.warning("Ce type de location est trop rare dans cette ville : l'estimation sera peu fiable.")
    property_type = right.selectbox(
        "Type de bien",
        property_types or city_choices["property_types"],
        format_func=lambda p: labels.PROPERTY_TYPES.get(p, p),
    )

    cols = st.columns(4)
    accommodates = cols[0].number_input("Voyageurs", *limits["accommodates"], value=2)
    bedrooms = cols[1].number_input("Chambres", *limits["bedrooms"], value=1, help="0 pour un studio.")
    beds = cols[2].number_input("Lits", *limits["beds"], value=1)
    bathrooms = cols[3].number_input("Salles de bain", *map(float, limits["bathrooms"]), value=1.0, step=0.5)
    bathrooms_shared = st.checkbox("Salle de bain partagée")

    st.subheader("Équipements et règles")
    st.caption("Les équipements les plus courants sont déjà sélectionnés (en rouge) : cliquez pour "
               "retirer ceux que vous n'avez pas et ajouter les autres. Plus la liste est complète, plus l'estimation est fiable.")
    amenities = []
    for group, items in labels.AMENITY_GROUPS.items():
        known = [a for a in items if a in choices["amenities"]]
        amenities += st.pills(
            group, known, selection_mode="multi", format_func=items.get,
            default=[a for a in known if a in labels.COMMON_AMENITIES],
        )
    main = {a for items in labels.AMENITY_GROUPS.values() for a in items}
    with st.expander("Autres équipements (libellés Airbnb, en anglais)"):
        amenities += st.multiselect(
            "Autres équipements", [a for a in choices["amenities"] if a not in main],
            placeholder="Choisir des équipements", label_visibility="collapsed",
        )
    minimum_nights = st.number_input(
        "Nombre minimum de nuits", *limits["minimum_nights"], value=2,
        help="Les séjours de 30 nuits ou plus ont un prix mensuel : le modèle ne les couvre pas.",
    )

    return {
        "city": city,
        "neighbourhood": neighbourhood,
        "property_type": property_type,
        "room_type": room_type,
        "accommodates": accommodates,
        "bedrooms": float(bedrooms),
        "beds": float(beds),
        "bathrooms": bathrooms,
        "bathrooms_shared": bathrooms_shared,
        "amenities": amenities,
        "minimum_nights": minimum_nights,
    }


def show_results(results: list[dict]) -> None:
    """Affiche le prix de chaque modèle côte à côte, avec son erreur moyenne."""
    for col, result in zip(st.columns(len(results)), results):
        with col.container(border=True):
            st.metric(result["name"], f"{result['price']:.0f} € / nuit")
            if result["mae_eur"] is not None:
                st.caption(f"Erreur moyenne dans cette ville : {result['mae_eur']:.0f} € par nuit.")
            st.caption(result["description"])
    st.caption(
        "Prix d'un séjour réservable, remises déduites, sans frais de ménage ni de service. "
        "Erreurs mesurées en validation croisée sur des annonces complètes, depuis mars 2026. Avec ce formulaire "
        "(quartier au lieu de l'adresse, équipements principaux), comptez environ 10 % d'erreur en plus."
    )


def main() -> None:
    st.set_page_config(page_title="Prix d'une nuit AirBnB")
    st.title("Quel prix pour votre logement ?")
    st.write("Décrivez votre logement pour obtenir une estimation du prix par nuit.")

    listing = read_listing(form_choices())
    if st.button("Estimer le prix", type="primary"):
        with st.spinner("Calcul en cours..."):
            show_results(predict_all(listing))


main()
