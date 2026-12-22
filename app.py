import base64
import re
from pathlib import Path

import streamlit as st

from ia import (proposer, points_attention, message_budget_insuffisant, BUDGET_MINIMUM,
                BUDGET_MINIMUM_SANS_CARTE,
                extraire_contraintes, decrire_contraintes, minimum_pour, en_bref)
from regles import prix_total, est_gpu_integree
from catalogue import mention_prix, prix_anciens, prix_non_verifies

ASSETS = Path(__file__).parent / "assets"
FAVICON = str(ASSETS / "lucky-favicon.svg")
LUCKY_ANIME = (ASSETS / "lucky-anime.svg").read_text(encoding="utf-8")

# Le minimum n'est pas écrit à la main : il est calculé à partir du catalogue
# (prix de la config valide la moins chère). None si aucun PC n'est possible.
# Le seuil de départ est le plus bas : un PC de bureautique sans carte graphique.
BUDGET_MIN, BUDGET_MAX = BUDGET_MINIMUM_SANS_CARTE, 5000

PROFILS = {
    "Gaming": "gaming",
    "Création / montage": "creation",
    "Bureautique": "bureautique",
    "Polyvalent": "polyvalent",
}

# Mots-clés pour deviner l'usage à partir d'une phrase libre
MOTS_USAGE = {
    "gaming": ["jeu", "jeux", "jouer", "joue", "gaming", "gamer", "fps", "1080p", "1440p", "4k",
               "fortnite", "valorant", "minecraft", "warzone", "steam", "esport"],
    "creation": ["montage", "vidéo", "video", "création", "creation", "créer", "3d", "blender",
                 "photo", "photoshop", "premiere", "davinci", "streaming", "stream", "rendu", "musique"],
    "bureautique": ["bureautique", "bureau", "office", "word", "excel", "internet", "mails", "mail",
                    "études", "etudes", "cours", "navigation", "basique", "simple"],
    "polyvalent": ["polyvalent", "polyvalente", "mixte", "un peu de tout", "tout faire"],
}

NOMS_PROFILS = {"gaming": "gaming", "creation": "création / montage", "bureautique": "bureautique",
                "polyvalent": "polyvalent"}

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
}
.stApp header { background: transparent; }
.stApp [data-testid="stTable"] table { background: #FBF7EC; }
.stApp [data-testid="stTable"] th { font-family: Georgia, serif; }

[data-testid="stMainBlockContainer"], [data-testid="stBottomBlockContainer"] { max-width: 980px; margin: 0 auto; }

/* Barre latérale : panneau en jean avec coutures */
[data-testid="stSidebar"] {
  background-color: var(--jean-fonce);
  background-image:
    repeating-linear-gradient(-35deg, rgba(255,255,255,.07) 0 2px, transparent 2px 6px),
    linear-gradient(180deg, #4A79B3, #22436C);
  box-shadow: inset -6px 0 12px rgba(0,0,0,.25);
}
[data-testid="stSidebar"] > div:first-child { border-right: 2px dashed rgba(232,163,60,.75); margin-right: 8px; }

/* Marque dans la barre latérale : icône + nom gravé */
.marque { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 4px 0 18px; }
.marque img { width: 112px; height: auto; filter: drop-shadow(0 8px 8px rgba(0,0,0,.35)); }
.marque .nom {
  font-family: Georgia, serif; font-weight: 700; font-size: 34px; line-height: 1.1; margin-top: 12px;
  color: #FFF6E6; text-shadow: 0 -1px 0 rgba(0,0,0,.45), 0 2px 3px rgba(0,0,0,.3);
}
.marque .slogan {
  font-family: Georgia, serif; font-size: 11px; letter-spacing: 3px; margin-top: 6px;
  color: #F2C27A; text-transform: uppercase;
}
.marque .couture { width: 70%; border-top: 2px dashed rgba(232,163,60,.75); margin-top: 18px; }

/* Avatar de Lucky à côté de ses messages */
.avatar-lucky { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.avatar-lucky img { width: 100%; max-width: 132px; height: auto; filter: drop-shadow(0 6px 6px rgba(0,0,0,.28)); }
.avatar-lucky.petit img { max-width: 48px; margin-top: 2px; filter: drop-shadow(0 2px 3px rgba(0,0,0,.25)); }
.ecusson {
  font-family: Georgia, serif; font-weight: 700; font-size: 11px; color: var(--brun) !important;
  background: linear-gradient(180deg, #F6E7C8, #E3C99A); padding: 3px 10px; border-radius: 999px;
  outline: 1.5px dashed rgba(90,70,48,.45); outline-offset: -4px; white-space: nowrap;
  box-shadow: 0 2px 4px rgba(0,0,0,.25), inset 0 1px 0 rgba(255,255,255,.7);
}

/* Bulles façon messagerie : Lucky à gauche (papier), toi à droite (jean) */
[class*="st-key-lucky-"] {
  width: fit-content !important; max-width: 100%;
  background: var(--papier); border: 1px solid #DCCFB4; border-radius: 4px 20px 20px 20px;
  padding: 12px 18px; box-shadow: 0 2px 0 #fff inset, 0 4px 10px rgba(80,60,30,.12);
}
[class*="st-key-moi-"] {
  width: fit-content !important; max-width: 100%; margin-left: auto;
  background-color: var(--jean);
  background-image: repeating-linear-gradient(-35deg, rgba(255,255,255,.06) 0 2px, transparent 2px 6px);
  border: 1px solid var(--jean-fonce); border-radius: 20px 4px 20px 20px; padding: 10px 18px;
  outline: 2px dashed rgba(232,163,60,.8); outline-offset: -6px;
  box-shadow: 0 4px 10px rgba(30,50,80,.18);
}
[class*="st-key-moi-"] * { color: #fff !important; }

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
/* « En bref » : plus petit et plus discret que l'explication */
[class*="st-key-en-bref"] {
  border-top: 1px dashed #DCCFB4; padding-top: 6px; gap: 0.2rem;
}
[class*="st-key-en-bref"] p, [class*="st-key-en-bref"] li {
  font-size: 0.85rem; line-height: 1.45; color: #7A6650;
}
[class*="st-key-en-bref"] li { margin-bottom: 0.1rem; }
[class*="st-key-en-bref"] strong { color: #6B5842; }
/* Points d'attention : petite étiquette papier jaune (couleurs fournies par le thème) */
.stApp [data-testid="stAlert"] > div {
  border: 1px solid #E5C77E; border-left: 5px solid var(--couture);
  box-shadow: 0 2px 4px rgba(80,60,30,.12);
}
</style>
"""


# ---------------------------------------------------------------------------
# Compréhension des messages
# ---------------------------------------------------------------------------
def trouver_budget(texte):
    """Repère un montant dans la phrase : « 1200 », « 1 200 € », « 1,5k »…"""
    t = texte.lower().replace(" ", " ").replace("\xa0", " ")
    # Les noms de modèles ne sont pas des prix : RTX 4070, RX 7800 XT, Ryzen 7 7800X3D,
    # i5-14600K, Core Ultra 5 245K… On les retire avant de chercher un montant.
    t = re.sub(r"\b(?:rtx|gtx|rx|arc|radeon|geforce|ryzen\s*\d|core(?:\s*ultra)?\s*\d?|i[3579])"
               r"[\s-]*\d{3,5}\w*", " ", t)
    # « 1,5k » ou « 2k » = budget en milliers (mais pas « 14600k », qui est un modèle)
    m = re.search(r"(?<![\d.,])(\d{1,2}(?:[.,]\d+)?)\s*k\b", t)
    if m:
        return round(float(m.group(1).replace(",", ".")) * 1000)
    # On ignore les nombres qui ne sont pas des prix : 1440p, 144 Hz, 32 Go, 650 W, 7800x3d…
    pas_un_prix = r"(?!\s*(?:p\b|hz|go\b|gb\b|to\b|tb\b|fps|mhz|w\b))(?![a-df-z])"
    m = re.search(r"(?<![\w])(\d{1,2}(?: \d{3})+|\d{3,5})(?!\d)" + pas_un_prix, t)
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
    if scores["gaming"] and scores["creation"]:
        return "polyvalent"  # « un peu de jeu et de montage »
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
                 f"(entre {euros(BUDGET_MIN)} et {euros(BUDGET_MAX)})",
    }]
    st.session_state.budget = None
    st.session_state.profil = None
    st.session_state.precisions = None
    st.session_state.etape = "budget"
    st.session_state.humeur = "salut"
    st.session_state.en_attente = []  # messages reçus pendant que Lucky calcule


def euros(montant):
    """5000 -> « 5 000 € »"""
    return f"{montant:,} €".replace(",", "\u202f")


def dire(texte, humeur=None, budget_conseille=None):
    message = {"role": "assistant", "texte": texte}
    if budget_conseille:
        message["budget_conseille"] = budget_conseille  # affiche le bouton « Essayer avec … »
    st.session_state.messages.append(message)
    if humeur:
        st.session_state.humeur = humeur


def question_suivante():
    """Pose la question pour l'information qui manque encore."""
    s = st.session_state
    if s.budget is None:
        s.etape = "budget"
        dire(f"Quel est ton **budget** ? (entre {euros(BUDGET_MIN)} et {euros(BUDGET_MAX)})")
    elif s.profil is None:
        s.etape = "usage"
        dire("Super ! Et tu vas surtout l'utiliser pour quoi ? **Gaming**, **création / montage**, "
             "**bureautique** ou **polyvalent** (un peu de tout) ?")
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
            if s.profil:  # usage déjà connu : on donne le minimum de cet usage
                dire(message_budget_insuffisant(profil=s.profil), "oups",
                     budget_conseille=minimum_pour(profil=s.profil))
            else:
                # None : aucun PC avec carte graphique n'est possible avec ce catalogue
                avec_carte = ("" if BUDGET_MINIMUM is None else
                              f", et **{euros(BUDGET_MINIMUM)}** avec une carte graphique "
                              "(jeu, montage…)")
                dire(f"Avec ce catalogue, il faut au moins **{euros(BUDGET_MIN)}** pour un PC "
                     f"complet (en bureautique, sans carte graphique){avec_carte}. "
                     f"Veux-tu essayer avec {euros(BUDGET_MIN)} ?", "oups",
                     budget_conseille=BUDGET_MIN)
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
            # Nouvel usage : les anciennes précisions ne valent plus. Le message ne compte
            # comme précision que si c'est une vraie phrase (« Gaming » seul n'en est pas une).
            s.precisions = texte if len(texte.split()) > 4 else ""
        s.profil = profil

    if s.etape == "precisions":
        # Toute réponse compte comme précision, même « une Nvidia pour jouer » :
        # avant, un mot d'usage faisait reposer la question (et le bouton restait).
        s.precisions = "" if est_un_non(texte) else texte
    elif s.etape == "budget" and budget is None and profil is None:
        dire("Je n'ai pas trouvé de montant dans ton message 🤔 Donne-moi un nombre, par "
             "exemple « 1200 € ».", "oups")
        return
    elif s.etape == "usage" and profil is None and budget is None:
        dire("Je n'ai pas bien compris l'usage… Choisis **Gaming**, **Création / montage**, "
             "**Bureautique** ou **Polyvalent** (tu peux cliquer sur les boutons).", "oups")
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


@st.cache_data(show_spinner=False, ttl=3600, max_entries=50)
def extraire_memorise(precisions):
    """ia.extraire_contraintes, gardé en mémoire 1 heure (même texte = même réponse)."""
    return extraire_contraintes(precisions)


@st.cache_data(show_spinner=False, ttl=3600, max_entries=50)
def proposer_memorise(budget, profil, precisions, contraintes):
    """Appelle ia.proposer et garde le résultat en mémoire pendant 1 heure.

    Si la page est relancée juste après le calcul, Lucky retrouve le résultat
    tout de suite au lieu de refaire 15 secondes de calcul.
    """
    return proposer(budget, profil, precisions, contraintes)


def ce_que_j_ai_retenu(precisions, contraintes):
    """Phrase qui montre ce que Lucky a compris des précisions (vide s'il n'y en a pas)."""
    if contraintes:
        return f"J'ai retenu : **{decrire_contraintes(contraintes)}**."
    if precisions:
        return ("Dans tes précisions, je n'ai rien retenu de précis : je sais filtrer la marque "
                "de la carte graphique, celle du processeur et la quantité de RAM. Je garde "
                "quand même ton message en tête pour choisir.")
    return ""


def chercher():
    """Lance la recherche (ia.proposer) et range le résultat dans la conversation."""
    s = st.session_state
    try:
        contraintes = extraire_memorise(s.precisions or "")
        config, explication = proposer_memorise(s.budget, s.profil, s.precisions or "",
                                                contraintes)
    except Exception as erreur:  # Ollama éteint, modèle absent…
        s.etape = "fini"
        dire("Oups, je n'arrive pas à joindre mon cerveau (Ollama). Vérifie qu'Ollama est bien "
             f"lancé, puis réessaie.\n\n`{type(erreur).__name__}: {erreur}`", "oups")
        return
    s.etape = "fini"
    if config is None:
        minimum = minimum_pour(contraintes, s.profil)
        conseil = minimum if minimum is not None and minimum > s.budget else None
        dire(explication, "oups", budget_conseille=conseil)
        return
    retenu = ce_que_j_ai_retenu(s.precisions, contraintes)
    s.messages.append({
        "role": "assistant",
        "texte": (f"{retenu}\n\n" if retenu else "")
                 + f"Voilà ce que je te propose pour **{s.budget} €** en "
                 f"**{NOMS_PROFILS[s.profil]}** :",
        "config": config,
        "explication": explication,
        "points": points_attention(config, s.profil),
        "en_bref": en_bref(config, s.budget),
    })
    s.humeur = "content"


# ---------------------------------------------------------------------------
# Affichage
# ---------------------------------------------------------------------------
def svg_en_src(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()


FAVICON_SRC = svg_en_src(Path(FAVICON).read_text(encoding="utf-8"))


def avatar_html(humeur=None):
    """Lucky animé (dernier message) ou petite icône fixe (anciens messages).

    Lucky est une image SVG : ses animations CSS tournent à l'intérieur de l'image.
    """
    if humeur is None:
        return f'<div class="avatar-lucky petit"><img src="{FAVICON_SRC}" alt="Lucky"></div>'
    svg = LUCKY_ANIME.replace('class="lucky"', f'class="lucky humeur-{humeur}"', 1)
    return (f'<div class="avatar-lucky"><img src="{svg_en_src(svg)}" alt="Lucky : {HUMEURS[humeur]}">'
            f'<div class="ecusson">{HUMEURS[humeur]}</div></div>')


def bulle_lucky(cle, humeur=None, large=False):
    """Colonne avatar à gauche + bulle papier. Renvoie la bulle pour y écrire."""
    if large:
        col_avatar, col_bulle = st.columns([1.5, 8.5], gap="small")
    else:
        col_avatar, col_bulle, _ = st.columns([1.5, 6.5, 2], gap="small")
    col_avatar.markdown(avatar_html(humeur), unsafe_allow_html=True)
    return col_bulle.container(key=f"lucky-{cle}")


def bulle_moi(cle, texte):
    _, col_bulle = st.columns([2.5, 7.5])
    with col_bulle.container(key=f"moi-{cle}"):
        st.markdown(texte)


def ligne_du_tableau(categorie, composant):
    """Une ligne du tableau : composant, prix, boutique et lien (s'il y a une offre)."""
    offre = composant.get("offre")
    if offre:
        boutique = offre["boutique"]
    elif est_gpu_integree(composant):
        boutique = "—"  # la puce intégrée ne s'achète pas
    else:
        boutique = "prix non vérifié"
    return {
        "Catégorie": LIBELLES[categorie],
        "Composant": "Intégrée au processeur" if est_gpu_integree(composant)
        else f"{composant['marque']} {composant['modele']}",
        "Prix (€)": composant["prix_eur"],
        "Boutique": boutique,
        # Lien Markdown : Streamlit l'ouvre dans un nouvel onglet
        "Lien": f"[Voir sur {offre['boutique']}]({offre['url']})" if offre else "—",
    }


def afficher_message(i, msg, humeur=None):
    if msg["role"] == "user":
        bulle_moi(i, msg["texte"])
        return
    with bulle_lucky(i, humeur, large="config" in msg):
        st.markdown(msg["texte"])
        if "config" in msg:
            config = msg["config"]
            # 1. Explication : l'IA reformule les raisons calculées par le code
            if msg.get("explication"):
                st.markdown(msg["explication"])
            # 2. Tableau des composants
            st.table([ligne_du_tableau(cat, c) for cat, c in config.items()])
            st.markdown(f'<div class="recap-prix">Total : {prix_total(config)} €</div>',
                        unsafe_allow_html=True)
            # D'où viennent les prix, et lesquels sont peut-être dépassés
            st.caption(mention_prix(config))
            if prix_non_verifies(config):
                st.caption("Certains prix viennent de notre catalogue et peuvent être dépassés.")
            for categorie, jours in prix_anciens(config):
                st.caption(f"⚠️ {LIBELLES[categorie]} : prix relevé il y a {jours} jours, "
                           "peut avoir changé.")
            # 3. « En bref » : ce que le tableau ne montre pas (petit et discret)
            if msg.get("en_bref"):
                with st.container(key=f"en-bref-{i}"):
                    st.markdown("**En bref**")
                    st.markdown("\n".join(f"- **{libelle}** : {texte}"
                                           for libelle, texte in msg["en_bref"]))
            # 4. Points à surveiller
            if msg["points"]:
                st.markdown("### À savoir")
                for point in msg["points"]:
                    st.warning(point)
            st.caption("Tu peux me demander une variante : « et avec 1500 € ? », "
                       "« plutôt pour du montage »…")


def repondre_par_bouton(texte):
    st.session_state.entree = texte


st.set_page_config(page_title="LuckyWare", page_icon=FAVICON, layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(STYLE, unsafe_allow_html=True)

# Catalogue sans aucun PC possible : Lucky le dit clairement au lieu de planter
if BUDGET_MIN is None:
    with bulle_lucky("catalogue-vide", "oups"):
        st.markdown(f"{message_budget_insuffisant()} Vérifie les fichiers du catalogue "
                    "(dossier `data/`), puis relance l'application.")
    st.stop()

if "messages" not in st.session_state:
    initialiser()

s = st.session_state
if "en_attente" not in s:
    s.en_attente = []

# Pendant le calcul (étape « recherche »), la saisie et les boutons sont bloqués.
# Sinon, un message ou un clic relancerait la page et couperait le calcul en cours.
recherche = s.etape == "recherche"
saisie = st.chat_input(
    "Lucky réfléchit… patiente quelques secondes" if recherche else "Écris ton message à Lucky…",
    disabled=recherche,
    key="saisie",  # clé fixe : c'est toujours la même zone, même si son texte d'aide change
)

# Tout message reçu (saisie ou bouton) passe par une file d'attente : s'il arrive
# pendant le calcul, il est gardé de côté et lu juste après, au lieu d'être perdu.
nouveau = saisie or s.pop("entree", None)
if nouveau:
    s.en_attente.append(nouveau)

# Le message est traité avant l'affichage, pour que Lucky réagisse tout de suite
while not recherche and s.en_attente:
    traiter(s.en_attente.pop(0))
    recherche = s.etape == "recherche"
    if recherche:
        # On redessine la page tout de suite : la saisie apparaît bloquée
        # avant que le calcul (environ 15 secondes) ne commence.
        st.rerun()

with st.sidebar:
    st.markdown(
        f'<div class="marque"><img src="{FAVICON_SRC}" alt="">'
        '<div class="nom">LuckyWare</div><div class="slogan">Votre conseiller PC</div>'
        '<div class="couture"></div></div>',
        unsafe_allow_html=True,
    )
    if st.button("🔄 Nouvelle conversation", use_container_width=True, disabled=recherche):
        initialiser()
        st.rerun()
    st.caption("Lucky vérifie la compatibilité de chaque pièce (socket, RAM, alimentation, "
               "boîtier, refroidissement) et reste dans ton budget.")

messages = st.session_state.messages
dernier_lucky = max(i for i, m in enumerate(messages) if m["role"] == "assistant")
for i, message in enumerate(messages):
    anime = i == dernier_lucky and not recherche
    afficher_message(i, message, st.session_state.humeur if anime else None)

# Messages envoyés pendant le calcul : affichés tout de suite, lus après la recherche
for j, texte in enumerate(s.en_attente):
    bulle_moi(f"attente-{j}", texte)
if s.en_attente:
    _, zone = st.columns([2.5, 7.5])
    zone.caption("Lucky lira ce message juste après sa recherche.")

# Réponses rapides, sous la dernière bulle de Lucky
budget_conseille = messages[-1].get("budget_conseille")
if budget_conseille and not recherche:
    _, zone = st.columns([1.5, 8.5], gap="small")
    zone.button(f"Essayer avec {euros(budget_conseille)}", on_click=repondre_par_bouton,
                args=(f"{budget_conseille} €",))

etape = st.session_state.etape
if etape in ("usage", "precisions"):
    _, zone = st.columns([1.5, 8.5], gap="small")
    with zone:
        if etape == "usage":
            for col, libelle in zip(st.columns(len(PROFILS)), PROFILS):
                col.button(libelle, on_click=repondre_par_bouton, args=(libelle,),
                           use_container_width=True)
        else:
            st.button("Pas de précisions", on_click=repondre_par_bouton, args=("Non",))

if recherche:
    # Lucky réfléchit pendant que le programme cherche la meilleure config
    with bulle_lucky("attente", "reflechit"):
        with st.spinner("Je compare les configurations… ça prend environ 15 secondes"):
            chercher()
    st.rerun()  # nouvelle page : la saisie est débloquée et les messages en attente sont lus
