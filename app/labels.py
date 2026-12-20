"""Textes affichés en français. Les clés sont les valeurs attendues par le modèle."""

CITIES = {"bordeaux": "Bordeaux", "lyon": "Lyon", "paris": "Paris", "pays-basque": "Pays Basque"}

ROOM_TYPES = {
    "Entire home/apt": "Logement entier",
    "Private room": "Chambre privée",
    "Shared room": "Chambre partagée",
    "Hotel room": "Chambre d'hôtel",
}

PROPERTY_TYPES = {
    "Entire rental unit": "Appartement",
    "Entire condo": "Appartement en copropriété",
    "Entire serviced apartment": "Appartement avec services",
    "Entire loft": "Loft",
    "Entire home": "Maison",
    "Entire townhouse": "Maison de ville",
    "Entire vacation home": "Maison de vacances",
    "Entire villa": "Villa",
    "Entire cottage": "Cottage",
    "Entire bungalow": "Bungalow",
    "Entire cabin": "Cabane",
    "Entire chalet": "Chalet",
    "Entire guest suite": "Suite indépendante",
    "Entire guesthouse": "Maison d'amis",
    "Entire place": "Logement",
    "Tiny home": "Mini-maison",
    "Treehouse": "Cabane dans les arbres",
    "Boat": "Bateau",
    "Camper/RV": "Camping-car",
    "Farm stay": "Séjour à la ferme",
    "Private room": "Chambre",
    "Private room in rental unit": "Chambre dans un appartement",
    "Private room in condo": "Chambre dans un appartement en copropriété",
    "Private room in serviced apartment": "Chambre dans un appartement avec services",
    "Private room in loft": "Chambre dans un loft",
    "Private room in home": "Chambre dans une maison",
    "Private room in townhouse": "Chambre dans une maison de ville",
    "Private room in villa": "Chambre dans une villa",
    "Private room in guest suite": "Chambre dans une suite indépendante",
    "Private room in guesthouse": "Chambre dans une maison d'amis",
    "Private room in bed and breakfast": "Chambre d'hôtes",
    "Private room in casa particular": "Chambre chez l'habitant",
    "Private room in hostel": "Chambre en auberge",
    "Private room in nature lodge": "Chambre en lodge",
    "Private room in boat": "Chambre sur un bateau",
    "Room in hotel": "Chambre d'hôtel",
    "Room in boutique hotel": "Chambre d'hôtel de charme",
    "Room in aparthotel": "Chambre en résidence hôtelière",
    "Room in serviced apartment": "Chambre en appartement avec services",
    "Shared room in rental unit": "Partagée, dans un appartement",
    "Shared room in bed and breakfast": "Partagée, en chambre d'hôtes",
    "Shared room in guesthouse": "Partagée, dans une maison d'amis",
    "Shared room in hostel": "Partagée, en auberge",
    "Shared room in hotel": "Partagée, à l'hôtel",
}

# Types de bien qui ne commencent pas par « Entire » mais se louent en entier.
WHOLE_PLACES = {"Tiny home", "Treehouse", "Boat", "Camper/RV", "Farm stay"}

# Équipements montrés en premier, traduits et rangés par thème : les plus utiles au modèle
# (notebook 08, section 4). Les autres restent avec leur libellé Airbnb.
AMENITY_GROUPS = {
    "Cuisine": {
        "Kitchen": "Cuisine",
        "Refrigerator": "Réfrigérateur",
        "Freezer": "Congélateur",
        "Oven": "Four",
        "Microwave": "Micro-ondes",
        "Dishwasher": "Lave-vaisselle",
        "Dishes and silverware": "Vaisselle et couverts",
        "Cooking basics": "Ustensiles de cuisine",
        "Toaster": "Grille-pain",
        "Hot water kettle": "Bouilloire",
        "Coffee maker": "Cafetière",
        "Wine glasses": "Verres à vin",
        "Dining table": "Table à manger",
        "Breakfast": "Petit-déjeuner",
    },
    "Confort": {
        "Wifi": "Wifi",
        "TV": "Télévision",
        "Heating": "Chauffage",
        "Air conditioning": "Climatisation",
        "Central air conditioning": "Climatisation centrale",
        "Dedicated workspace": "Espace de travail",
        "Indoor fireplace": "Cheminée",
        "Elevator": "Ascenseur",
    },
    "Salle de bain et linge": {
        "Hot water": "Eau chaude",
        "Essentials": "Serviettes, draps, savon",
        "Shampoo": "Shampoing",
        "Hair dryer": "Sèche-cheveux",
        "Bathtub": "Baignoire",
        "Washer": "Lave-linge",
        "Free dryer – In unit": "Sèche-linge dans le logement",
        "Drying rack for clothing": "Étendoir",
        "Bed linens": "Linge de lit",
        "Extra pillows and blankets": "Oreillers et couvertures en plus",
        "Iron": "Fer à repasser",
        "Hangers": "Cintres",
        "Cleaning products": "Produits d'entretien",
    },
    "Extérieur et stationnement": {
        "Private patio or balcony": "Balcon ou terrasse privé",
        "Outdoor dining area": "Espace repas extérieur",
        "Pool": "Piscine",
        "Free parking on premises": "Parking gratuit sur place",
    },
    "Arrivée et services": {
        "Private entrance": "Entrée privée",
        "Self check-in": "Arrivée autonome",
        "Lockbox": "Boîte à clés",
        "Host greets you": "Accueil par l'hôte",
        "Pets allowed": "Animaux acceptés",
    },
    "Sécurité": {
        "Smoke alarm": "Détecteur de fumée",
        "Carbon monoxide alarm": "Détecteur de monoxyde de carbone",
        "Fire extinguisher": "Extincteur",
        "First aid kit": "Trousse de secours",
        "Safe": "Coffre-fort",
    },
}

# Présents dans plus de la moitié des annonces d'entraînement : cochés au départ dans le formulaire.
COMMON_AMENITIES = {
    "Kitchen", "Refrigerator", "Microwave", "Dishes and silverware", "Cooking basics", "Toaster",
    "Hot water kettle", "Wine glasses", "Dining table", "Wifi", "TV", "Heating", "Hot water", "Essentials",
    "Hair dryer", "Washer", "Bed linens", "Iron", "Hangers", "Cleaning products", "Smoke alarm",
}

# Accents perdus dans les données sources de Bordeaux : corrigés à l'affichage seulement.
NEIGHBOURHOODS = {
    "Ambars-et-Lagrave": "Ambarès-et-Lagrave",
    "Ambs": "Ambès",
    "Artigues-Prs-Bordeaux": "Artigues-près-Bordeaux",
    "Beaudsert": "Beaudésert",
    "Bgles": "Bègles",
    "Centre ville (Merignac)": "Centre ville (Mérignac)",
    "La Glacire": "La Glacière",
    "La Paillre-Compostelle": "La Paillère-Compostelle",
    "Le Taillan-Mdoc": "Le Taillan-Médoc",
    "Nos": "Noès",
    "Palmer-Gravires-Cavailles": "Palmer-Gravières-Cavailles",
    "Saint-Aubin-de-Mdoc": "Saint-Aubin-de-Médoc",
    "Saint-Mdard-en-Jalles": "Saint-Médard-en-Jalles",
}


def neighbourhood_label(name: str) -> str:
    """Rend un nom de quartier lisible, sans changer la valeur envoyée au modèle."""
    if "Ã" in name:
        # Pays Basque : texte UTF-8 lu comme du Latin-1, on fait l'opération inverse.
        return name.encode("latin-1").decode("utf-8")
    return NEIGHBOURHOODS.get(name, name)


def matches_room_type(property_type: str, room_type: str) -> bool:
    """Indique si un type de bien est cohérent avec le type de location choisi."""
    if room_type == "Entire home/apt":
        return property_type.startswith("Entire") or property_type in WHOLE_PLACES
    if room_type == "Private room":
        return property_type.startswith(("Private room", "Room in"))
    if room_type == "Shared room":
        return property_type.startswith("Shared room")
    return property_type.startswith("Room in")
