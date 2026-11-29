from pathlib import Path

import streamlit as st

from ia import proposer, points_attention
from regles import prix_total

PROFILS = {
    "Gaming": "gaming",
    "Création / montage": "creation",
    "Bureautique": "bureautique",
}

LIBELLES = {
    "cpu": "Processeur",
    "carte_mere": "Carte mère",
    "ram": "Mémoire RAM",
    "gpu": "Carte graphique",
    "alimentation": "Alimentation",
    "boitier": "Boîtier",
    "stockage": "Stockage",
    "refroidissement": "Refroidissement",
}

ASSETS = Path(__file__).parent / "assets"
MASCOTTE = str(ASSETS / "lucky.svg")

st.set_page_config(page_title="LuckyWare", page_icon=MASCOTTE)

col_mascotte, col_titre = st.columns([1, 5], vertical_alignment="center")
col_mascotte.image(MASCOTTE, width=96)
col_titre.title("LuckyWare")
st.write(
    "Dis-moi ton budget et ton usage : je te propose une configuration PC "
    "compatible, avec le prix total et les explications."
)

with st.form("formulaire"):
    budget = st.number_input(
        "Budget (€)", min_value=300, max_value=5000, value=1200, step=50
    )
    usage = st.selectbox("Usage principal", list(PROFILS))
    precisions = st.text_area(
        "Précisions (facultatif)",
        placeholder="Ex : je joue en 1440p, je veux un PC silencieux et évolutif",
    )
    envoye = st.form_submit_button("Trouver ma config")

if envoye:
    with st.spinner("Recherche de la meilleure configuration..."):
        config, explication = proposer(budget, PROFILS[usage], precisions)
    if config is None:
        st.error(explication)
    else:
        st.subheader("Ta configuration")
        lignes = [
            {
                "Catégorie": LIBELLES[cat],
                "Composant": f"{c['marque']} {c['modele']}",
                "Prix (€)": c["prix_eur"],
            }
            for cat, c in config.items()
        ]
        st.table(lignes)
        st.metric("Prix total", f"{prix_total(config)} €")
        st.subheader("Pourquoi cette config ?")
        st.write(explication)
        points = points_attention(config)
        if points:
            st.subheader("À savoir")
            for point in points:
                st.warning(point)