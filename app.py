import base64
import re
from pathlib import Path

import streamlit as st

from ia import proposer, points_attention
from regles import prix_total

ASSETS = Path(__file__).parent / "assets"
FAVICON = str(ASSETS / "lucky-favicon.svg")
LOGO = str(ASSETS / "logo-horizontal.svg")
LUCKY_ANIME = (ASSETS / "lucky-anime.svg").read_text(encoding="utf-8")

BUDGET_MIN, BUDGET_MAX = 300, 5000

PROFILS = {
    "Gaming": "gaming",
    "Création / montage": "creation",
    "Bureautique": "bureautique",
}

# Mots-clés pour deviner l'usage à partir d'une phrase libre
MOTS_USAGE = {
    "gaming": ["jeu", "jeux", "jouer", "joue", "gaming", "gamer", "fps", "1080p", "1440p", "4k",
               "fortnite", "valorant", "minecraft", "warzone", "steam", "esport"],
    "creation": ["montage", "vidéo", "video", "création", "creation", "créer", "3d", "blender",
                 "photo", "photoshop", "premiere", "davinci", "streaming", "stream", "rendu", "musique"],
    "bureautique": ["bureautique", "bureau", "office", "word", "excel", "internet", "mails", "mail",
                    "études", "etudes", "cours", "navigation", "basique", "simple"],
}

NOMS_PROFILS = {"gaming": "gaming", "creation": "création / montage", "bureautique": "bureautique"}

REPONSES_NON = {"non", "non merci", "rien", "aucune", "aucun", "pas de précisions", "c'est tout",
                "ça ira", "ca ira", "non c'est bon", "nope", "nan"}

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

HUMEURS = {
    "salut": "Lucky te salue",
    "ecoute": "Lucky t'écoute",
    "reflechit": "Lucky réfléchit…",
    "content": "Lucky est ravi !",
    "surpris": "Waouh !",
    "oups": "Oups…",
}

STYLE = """
<style>
:root {
  --lin: #EFE8D8; --papier: #FFFDF7; --encre: #3B2F22; --brun: #5A4630;
  --jean: #3A6699; --jean-fonce: #22436C; --couture: #E8A33C; --or: #C99A2E;
}
.stApp {
  background-color: var(--lin);
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/><feComponentTransfer><feFuncA type='table' tableValues='0 .13'/></feComponentTransfer></filter><rect width='160' height='160' filter='url(%23n)'/></svg>");
  color: var(--encre);
}
.stApp header { background: transparent; }
.stApp header *, .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stSpinner"], .stApp [data-testid="stTable"] th, .stApp [data-testid="stTable"] td {
  color: var(--encre);
}
.stApp [data-testid="stTable"] table { background: #FBF7EC; }
.stApp [data-testid="stTable"] th { background: #EFE5CF; font-family: Georgia, serif; }
.stApp [data-testid="stTable"] th, .stApp [data-testid="stTable"] td { border-color: #DCCFB4; }

/* Barre latérale : panneau en jean avec coutures */
[data-testid="stSidebar"] {
  background-color: var(--jean-fonce);
  background-image:
    repeating-linear-gradient(-35deg, rgba(255,255,255,.07) 0 2px, transparent 2px 6px),
    linear-gradient(180deg, #4A79B3, #22436C);
  box-shadow: inset -6px 0 12px rgba(0,0,0,.25);
}
[data-testid="stSidebar"] > div:first-child { border-right: 2px dashed rgba(232,163,60,.75); margin-right: 8px; }
[data-testid="stSidebar"] * { color: #F7F1E3; }
.scene-lucky { display: flex; flex-direction: column; align-items: center; gap: 10px; padding-top: 8px; }
.scene-lucky img { width: 210px; height: auto; filter: drop-shadow(0 10px 10px rgba(0,0,0,.35)); }
.ecusson {
  font-family: Georgia, serif; font-weight: 700; font-size: 15px; color: var(--brun) !important;
  background: linear-gradient(180deg, #F6E7C8, #E3C99A); padding: 6px 18px; border-radius: 999px;
  outline: 2px dashed rgba(90,70,48,.45); outline-offset: -5px;
  box-shadow: 0 3px 6px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.7);
}

/* Bulles de discussion */
[data-testid="stChatMessage"] {
  background: var(--papier); border: 1px solid #DCCFB4; border-radius: 18px; padding: 14px 16px;
  box-shadow: 0 2px 0 #fff inset, 0 4px 10px rgba(80,60,30,.12);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background-color: var(--jean);
  background-image: repeating-linear-gradient(-35deg, rgba(255,255,255,.06) 0 2px, transparent 2px 6px);
  border: 1px solid var(--jean-fonce);
  outline: 2px dashed rgba(232,163,60,.8); outline-offset: -7px;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) * { color: #fff; }
[data-testid="stChatMessageAvatarUser"] { background: var(--couture); }

/* Boutons façon étiquette en cuir */
.stButton > button {
  font-family: Georgia, serif; font-weight: 700; color: #FFF6E6;
  background: linear-gradient(180deg, #A06A38, #6B4220); border: 1px solid #4A2A12; border-radius: 999px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.35), 0 3px 5px rgba(0,0,0,.25);
}
.stButton > button:hover { color: #fff; border-color: #2E1A0B; filter: brightness(1.08); }
.stApp .stButton > button p, .stApp .stButton [data-testid="stMarkdownContainer"] { color: #FFF6E6; }

/* Zone de saisie incrustée */
[data-testid="stChatInput"] > div {
  background: var(--papier); border: 1px solid #CBBE9F; border-radius: 16px;
  box-shadow: inset 0 2px 5px rgba(80,60,30,.18);
}
[data-testid="stBottom"] > div { background: transparent; }

.recap-prix {
  font-family: Georgia, serif; font-size: 22px; font-weight: 700; color: var(--brun);
  text-shadow: 0 1px 0 #fff; margin: 6px 0 2px;
}
.stApp h3 { font-family: Georgia, serif !important; color: var(--brun) !important; }

/* Points d'attention : petite étiquette papier jaune */
.stApp [data-testid="stAlert"] > div {
  background: #FFF1CF; border: 1px solid #E5C77E; border-left: 5px solid var(--couture);
  border-radius: 10px; box-shadow: 0 2px 4px rgba(80,60,30,.12);
}
.stApp [data-testid="stAlert"] * { color: #5A3E10 !important; }
[data-testid="stChatInput"] > div:focus-within { border-color: var(--jean) !important; }
</style>
"""


# ---------------------------------------------------------------------------
# Compréhension des messages
# ---------------------------------------------------------------------------
def trouver_budget(texte):
    """Repère un montant dans la phrase : « 1200 », « 1 200 € », « 1,5k »…"""
    t = texte.lower().replace(" ", " ").replace("\xa0", " ")
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*k\b", t)
    if m:
        return round(float(m.group(1).replace(",", ".")) * 1000)
    # On ignore les nombres qui ne sont pas des prix : 1440p, 144 Hz, 32 Go, 650 W…
    pas_un_prix = r"(?!\s*(?:p\b|hz|go\b|gb\b|to\b|tb\b|fps|mhz|w\b))"
    m = re.search(r"(?<!\d)(\d{1,2}(?: \d{3})+|\d{3,5})(?!\d)" + pas_un_prix, t)
    if m:
        return int(m.group(1).replace(" ", ""))
    return None


def trouver_profil(texte):
    t = texte.lower()
    mots = set(re.findall(r"[\wéèêàùç]+", t))
    for libelle, profil in PROFILS.items():
        if t.strip() == libelle.lower():
            return profil
    scores = {p: sum(1 for m in liste if m in mots or (" " in m and m in t)) for p, liste in MOTS_USAGE.items()}
    meilleur = max(scores, key=scores.get)
    return meilleur if scores[meilleur] else None


def est_un_non(texte):
    return texte.lower().strip(" .!") in REPONSES_NON


# ---------------------------------------------------------------------------
# État de la conversation
# ---------------------------------------------------------------------------
def initialiser():
    st.session_state.messages = [{
        "role": "assistant",
        "texte": "Salut, moi c'est **Lucky** 🍀 ! Je vais t'aider à trouver une configuration PC "
                 "compatible et adaptée à toi.\n\nPour commencer : **quel est ton budget ?** "
                 "(entre 300 et 5 000 €)",
    }]
    st.session_state.budget = None
    st.session_state.profil = None
    st.session_state.precisions = None
    st.session_state.etape = "budget"
    st.session_state.humeur = "salut"


def dire(texte, humeur=None):
    st.session_state.messages.append({"role": "assistant", "texte": texte})
    if humeur:
        st.session_state.humeur = humeur


def question_suivante():
    """Pose la question pour l'information qui manque encore."""
    s = st.session_state
    if s.budget is None:
        s.etape = "budget"
        dire("Quel est ton **budget** ? (entre 300 et 5 000 €)")
    elif s.profil is None:
        s.etape = "usage"
        dire("Super ! Et tu vas surtout l'utiliser pour quoi ? **Gaming**, **création / montage** "
             "ou **bureautique** ?")
    elif s.precisions is None:
        s.etape = "precisions"
        dire("Noté ! Tu as des **précisions** ? Par exemple ta résolution d'écran, un PC "
             "silencieux, évolutif… Sinon, réponds simplement « non ».")
    else:
        s.etape = "recherche"


def traiter(texte):
    """Met à jour ce que Lucky sait à partir du message de l'utilisateur."""
    s = st.session_state
    s.messages.append({"role": "user", "texte": texte})
    s.humeur = "ecoute"

    budget = trouver_budget(texte)
    profil = trouver_profil(texte)
    nouvelle_demande = s.etape == "fini" and (budget is not None or profil is not None)

    if budget is not None:
        if budget < BUDGET_MIN:
            dire(f"Aïe, avec {budget} € je ne trouverai rien de correct… Il me faut au moins "
                 f"**{BUDGET_MIN} €**. Tu peux augmenter un peu ?", "oups")
            return
        if budget > BUDGET_MAX:
            dire(f"Waouh, {budget} € ! Mon catalogue s'arrête à **{BUDGET_MAX} €**, je pars "
                 "donc sur ce montant.", "surpris")
            budget = BUDGET_MAX
        elif budget >= 3000 and s.budget is None:
            dire(f"{budget} € ? Joli budget, on va pouvoir se faire plaisir !", "surpris")
        s.budget = budget
    if profil is not None:
        if nouvelle_demande and profil != s.profil:
            s.precisions = texte  # nouvel usage : les anciennes précisions ne valent plus
        s.profil = profil

    if s.etape == "precisions" and budget is None and profil is None:
        s.precisions = "" if est_un_non(texte) else texte
    elif s.etape == "budget" and budget is None and profil is None:
        dire("Je n'ai pas trouvé de montant dans ton message 🤔 Donne-moi un nombre, par "
             "exemple « 1200 € ».", "oups")
        return
    elif s.etape == "usage" and profil is None and budget is None:
        dire("Je n'ai pas bien compris l'usage… Choisis **Gaming**, **Création / montage** ou "
             "**Bureautique** (tu peux cliquer sur les boutons).", "oups")
        return
    elif s.etape == "fini" and not nouvelle_demande:
        dire("Si tu veux une autre config, donne-moi un **nouveau budget** ou un **autre usage** "
             "(par exemple « et avec 1500 € ? »), ou clique sur *Nouvelle conversation*.")
        return

    # Une phrase complète au premier message (« 1200 € pour jouer en 1440p ») sert aussi de précision
    if s.precisions is None and budget is not None and profil is not None and len(texte.split()) > 4:
        s.precisions = texte
    if nouvelle_demande:
        s.precisions = s.precisions or ""
        dire("C'est parti, je relance la recherche avec ces nouveaux critères !")

    question_suivante()


def chercher():
    """Lance la recherche (ia.proposer) et range le résultat dans la conversation."""
    s = st.session_state
    try:
        config, explication = proposer(s.budget, s.profil, s.precisions or "")
    except Exception as erreur:  # Ollama éteint, modèle absent…
        s.etape = "fini"
        dire("Oups, je n'arrive pas à joindre mon cerveau (Ollama). Vérifie qu'Ollama est bien "
             f"lancé, puis réessaie.\n\n`{type(erreur).__name__}: {erreur}`", "oups")
        return
    s.etape = "fini"
    if config is None:
        dire(f"{explication} Essaie avec un budget un peu plus élevé ?", "oups")
        return
    s.messages.append({
        "role": "assistant",
        "texte": f"Voilà ce que je te propose pour **{s.budget} €** en "
                 f"**{NOMS_PROFILS[s.profil]}** :",
        "config": config,
        "explication": explication,
        "points": points_attention(config),
    })
    s.humeur = "content"


# ---------------------------------------------------------------------------
# Affichage
# ---------------------------------------------------------------------------
def lucky_html(humeur):
    """Lucky en image SVG : ses animations CSS tournent à l'intérieur de l'image."""
    svg = LUCKY_ANIME.replace('class="lucky"', f'class="lucky humeur-{humeur}"', 1)
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()
    return (f'<div class="scene-lucky"><img src="{src}" alt="Lucky : {HUMEURS[humeur]}">'
            f'<div class="ecusson">{HUMEURS[humeur]}</div></div>')


def afficher_lucky(zone, humeur):
    zone.markdown(lucky_html(humeur), unsafe_allow_html=True)


def afficher_message(msg):
    avatar = FAVICON if msg["role"] == "assistant" else "user"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["texte"])
        if "config" in msg:
            config = msg["config"]
            st.table([
                {"Catégorie": LIBELLES[cat], "Composant": f"{c['marque']} {c['modele']}",
                 "Prix (€)": c["prix_eur"]}
                for cat, c in config.items()
            ])
            st.markdown(f'<div class="recap-prix">Total : {prix_total(config)} €</div>',
                        unsafe_allow_html=True)
            st.markdown("### Pourquoi cette config ?")
            st.markdown(msg["explication"])
            if msg["points"]:
                st.markdown("### À savoir")
                for point in msg["points"]:
                    st.warning(point)
            st.caption("Tu peux me demander une variante : « et avec 1500 € ? », "
                       "« plutôt pour du montage »…")


def repondre_par_bouton(texte):
    st.session_state.entree = texte


st.set_page_config(page_title="LuckyWare", page_icon=FAVICON, layout="centered",
                   initial_sidebar_state="expanded")
st.markdown(STYLE, unsafe_allow_html=True)

if "messages" not in st.session_state:
    initialiser()

with st.sidebar:
    scene = st.empty()
    afficher_lucky(scene, st.session_state.humeur)
    st.write("")
    if st.button("🔄 Nouvelle conversation", use_container_width=True):
        initialiser()
        st.rerun()
    st.caption("Lucky vérifie la compatibilité de chaque pièce (socket, RAM, alimentation, "
               "boîtier, refroidissement) et reste dans ton budget.")

st.image(LOGO, width=380)

for message in st.session_state.messages:
    afficher_message(message)

# Réponses rapides selon l'étape
etape = st.session_state.etape
if etape == "budget":
    colonnes = st.columns(4)
    for col, montant in zip(colonnes, (800, 1200, 1800, 2500)):
        col.button(f"{montant} €", on_click=repondre_par_bouton, args=(f"{montant} €",),
                   use_container_width=True)
elif etape == "usage":
    colonnes = st.columns(3)
    for col, libelle in zip(colonnes, PROFILS):
        col.button(libelle, on_click=repondre_par_bouton, args=(libelle,), use_container_width=True)
elif etape == "precisions":
    st.button("Pas de précisions", on_click=repondre_par_bouton, args=("Non",))

saisie = st.chat_input("Écris ton message à Lucky…")
entree = saisie or st.session_state.pop("entree", None)

if entree:
    deja_affiches = len(st.session_state.messages)
    traiter(entree)
    if st.session_state.etape == "recherche":
        # Lucky réfléchit pendant que le programme cherche la meilleure config
        afficher_lucky(scene, "reflechit")
        for message in st.session_state.messages[deja_affiches:]:
            afficher_message(message)
        with st.chat_message("assistant", avatar=FAVICON):
            with st.spinner("Je compare les configurations compatibles…"):
                chercher()
    st.rerun()
