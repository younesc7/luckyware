"""Tests de la conversation dans l'appli (app.py), sans Ollama.

On remplace l'IA par une fausse IA très simple : ces tests vérifient le
comportement de l'appli (budget, précisions, messages de Lucky), pas l'IA.
"""
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import ia
from catalogue_exemple import CATALOGUE_EXEMPLE
from generateur import filtrer_catalogue, meilleures_configs

CATALOGUE = CATALOGUE_EXEMPLE
NVIDIA = {"marque_gpu": "Nvidia"}


def faux_extraire(precisions):
    texte = (precisions or "").lower()
    return dict(NVIDIA) if "nvidia" in texte or "rtx" in texte else {}


def faux_proposer(budget, profil, precisions="", contraintes=None):
    configs = meilleures_configs(filtrer_catalogue(CATALOGUE, contraintes), budget, profil, 1)
    if not configs:
        return None, ia.message_budget_insuffisant(contraintes)
    return configs[0], "Explication de test."


@pytest.fixture
def appli(monkeypatch):
    monkeypatch.setattr(ia, "extraire_contraintes", faux_extraire)
    monkeypatch.setattr(ia, "proposer", faux_proposer)
    st.cache_data.clear()
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    return at


def ecrire(at, texte):
    at.chat_input[0].set_value(texte).run()


def textes_de_lucky(at):
    return [m["texte"] for m in at.session_state["messages"] if m["role"] == "assistant"]


def jusqu_aux_precisions(at, budget="1200 €"):
    ecrire(at, budget)
    ecrire(at, "Gaming")
    assert at.session_state["etape"] == "precisions"


@pytest.mark.parametrize("texte, budget", [
    ("1200 €", 1200), ("1 500 €", 1500), ("1,5k", 1500), ("2k pour jouer", 2000),
])
def test_les_budgets_sont_toujours_compris(appli, texte, budget):
    ecrire(appli, texte)
    assert appli.session_state["budget"] == budget


@pytest.mark.parametrize("precision", [
    "RTX 4070", "un Ryzen 7 7800X3D", "un i5-14600K", "une RX 7800 XT", "Core Ultra 5 245K",
])
def test_un_nom_de_modele_n_est_pas_pris_pour_un_budget(appli, precision):
    jusqu_aux_precisions(appli)
    ecrire(appli, precision)
    assert appli.session_state["budget"] == 1200
    assert appli.session_state["precisions"] == precision


def test_precision_avec_un_mot_d_usage_est_enregistree(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "une Nvidia pour jouer")
    assert appli.session_state["precisions"] == "une Nvidia pour jouer"
    assert appli.session_state["etape"] == "fini"
    assert "Pas de précisions" not in [b.label for b in appli.button]


def test_lucky_montre_ce_qu_il_a_retenu(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "carte graphique Nvidia")
    assert "J'ai retenu : **carte graphique Nvidia**." in textes_de_lucky(appli)[-1]


def test_lucky_dit_quand_il_n_a_rien_retenu(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "je veux un PC silencieux")
    assert "je n'ai rien retenu de précis" in textes_de_lucky(appli)[-1]


def test_sans_precisions_pas_de_phrase_retenu(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "non")
    dernier = textes_de_lucky(appli)[-1]
    assert "retenu" not in dernier
    assert dernier.startswith("Voilà ce que je te propose")


@pytest.fixture
def catalogue_sans_offres():
    """Données de départ : le catalogue d'exemple, sans aucune offre (voir conftest.py)."""
    assert ia.CATALOGUE == CATALOGUE_EXEMPLE


def test_budget_trop_juste_pour_les_criteres_propose_le_minimum_avec_criteres(
        catalogue_sans_offres, appli):
    minimum = ia.minimum_pour(NVIDIA)
    budget = minimum - 1
    assert budget >= ia.BUDGET_MINIMUM  # sinon l'appli refuse avant même de chercher
    jusqu_aux_precisions(appli, f"{budget} €")
    ecrire(appli, "carte graphique Nvidia")
    assert f"au moins {minimum} €" in textes_de_lucky(appli)[-1]
    boutons = [b.label.replace("\u202f", "") for b in appli.button]
    assert f"Essayer avec {minimum} €" in boutons


# --- Budget minimum selon l'usage ---

def boutons_essayer(at):
    return [b.label.replace("\u202f", "") for b in at.button if b.label.startswith("Essayer")]


def test_budget_trop_bas_sans_usage_donne_les_deux_minimums(appli):
    ecrire(appli, f"{ia.BUDGET_MINIMUM_SANS_CARTE - 1} €")
    dernier = textes_de_lucky(appli)[-1].replace("\u202f", "")
    assert f"{ia.BUDGET_MINIMUM_SANS_CARTE} €" in dernier
    assert f"{ia.BUDGET_MINIMUM} €" in dernier
    assert boutons_essayer(appli) == [f"Essayer avec {ia.BUDGET_MINIMUM_SANS_CARTE} €"]


def test_budget_trop_bas_pour_le_gaming_donne_le_minimum_gaming(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "non")
    ecrire(appli, f"et avec {ia.BUDGET_MINIMUM_SANS_CARTE - 1} € ?")
    assert f"au moins {ia.BUDGET_MINIMUM} €" in textes_de_lucky(appli)[-1]
    assert boutons_essayer(appli) == [f"Essayer avec {ia.BUDGET_MINIMUM} €"]


# --- Usage polyvalent ---

def test_bouton_polyvalent(appli):
    ecrire(appli, "1200 €")
    assert "Polyvalent" in [b.label for b in appli.button]
    next(b for b in appli.button if b.label == "Polyvalent").click().run()
    assert appli.session_state["profil"] == "polyvalent"


@pytest.mark.parametrize("texte", ["un peu de jeu et de montage", "polyvalent", "un peu de tout"])
def test_phrases_comprises_comme_polyvalent(appli, texte):
    ecrire(appli, "1200 €")
    ecrire(appli, texte)
    assert appli.session_state["profil"] == "polyvalent"


# --- Affichage d'un PC sans carte graphique ---

def test_bureautique_affiche_la_puce_integree(appli):
    ecrire(appli, "600 €")
    ecrire(appli, "Bureautique")
    ecrire(appli, "non")
    tableau = appli.table[-1].value
    ligne = tableau[tableau["Catégorie"] == "Carte graphique"].iloc[0]
    assert ligne["Composant"] == "Intégrée au processeur"
    assert ligne["Prix (€)"] == 0


def test_changer_d_usage_avec_un_seul_mot_n_est_pas_une_precision(appli):
    ecrire(appli, "1200 €")
    ecrire(appli, "Bureautique")
    ecrire(appli, "non")
    ecrire(appli, "Gaming")
    assert appli.session_state["profil"] == "gaming"
    assert appli.session_state["precisions"] == ""
    assert "retenu" not in textes_de_lucky(appli)[-1]


def test_changer_d_usage_avec_une_phrase_garde_la_phrase(appli):
    ecrire(appli, "1200 €")
    ecrire(appli, "Bureautique")
    ecrire(appli, "non")
    ecrire(appli, "plutôt du gaming avec une carte Nvidia")
    assert appli.session_state["precisions"] == "plutôt du gaming avec une carte Nvidia"
    assert "J'ai retenu : **carte graphique Nvidia**." in textes_de_lucky(appli)[-1]


# --- Ordre d'affichage : explication, tableau, « En bref », « À savoir » ---

def elements_dans_l_ordre(noeud):
    """Tous les éléments de la page, dans l'ordre d'affichage."""
    yield noeud
    for enfant in getattr(noeud, "children", {}).values():
        yield from elements_dans_l_ordre(enfant)


def test_ordre_explication_tableau_en_bref_a_savoir(appli):
    jusqu_aux_precisions(appli, f"{ia.BUDGET_MINIMUM} €")  # petite config : points À savoir
    ecrire(appli, "non")
    ordre = []
    for element in elements_dans_l_ordre(appli.main):
        if element.type == "table":
            ordre.append("tableau")
        elif element.type == "markdown" and element.value == "Explication de test.":
            ordre.append("explication")
        elif element.type == "markdown" and element.value == "**En bref**":
            ordre.append("en bref")
        elif element.type == "markdown" and element.value == "### À savoir":
            ordre.append("à savoir")
    assert ordre == ["explication", "tableau", "en bref", "à savoir"]


def test_explication_en_texte_normal_et_en_bref_sans_nom_de_modele(appli):
    jusqu_aux_precisions(appli)
    ecrire(appli, "non")
    textes = [m.value for m in appli.markdown]
    assert "Explication de test." in textes
    assert "*Explication de test.*" not in textes
    assert "Pourquoi cette config ?" not in " ".join(textes)
    liste = textes[textes.index("**En bref**") + 1]
    for libelle in ("Processeur", "Carte graphique", "Alimentation", "Budget"):
        assert f"- **{libelle}** :" in liste
    assert ia.noms_cites(liste) == set()


def test_en_bref_affiche_en_plus_petit_et_plus_discret(appli):
    style = next(m.value for m in appli.markdown if "<style>" in m.value)
    regle = style[style.index('[class*="st-key-en-bref"] p'):]
    regle = regle[:regle.index("}")]
    assert "font-size: 0.85rem" in regle
    assert "color: #7A6650" in regle


# --- Prix des boutiques : boutique, lien, mention et prix anciens ---
from datetime import date
from catalogue import appliquer_offres


def catalogue_avec_offres():
    """Une offre pour chaque composant : TopAchat d'aujourd'hui pour les processeurs,
    Amazon relevée le 1er janvier 2026 (donc ancienne) pour tout le reste."""
    offres = {}
    for categorie, composants in ia._CATALOGUE_DE_BASE.items():
        for c in composants:
            if categorie == "cpu":
                o = {"boutique": "TopAchat", "date_releve": date.today(),
                     "url": f"https://www.topachat.com/pages/{c['id']}.html"}
            else:
                o = {"boutique": "Amazon", "date_releve": date(2026, 1, 1),
                     "url": f"https://www.amazon.fr/dp/{c['id']}"}
            offres[c["id"]] = [dict(o, prix_eur=c["prix_eur"])]
    return appliquer_offres(ia._CATALOGUE_DE_BASE, offres)


@pytest.fixture
def appli_avec_offres(monkeypatch):
    catalogue = catalogue_avec_offres()

    def proposer_avec_offres(budget, profil, precisions="", contraintes=None):
        return meilleures_configs(catalogue, budget, profil, 1)[0], "Explication de test."

    monkeypatch.setattr(ia, "extraire_contraintes", faux_extraire)
    monkeypatch.setattr(ia, "proposer", proposer_avec_offres)
    st.cache_data.clear()
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    jusqu_aux_precisions(at)
    ecrire(at, "non")
    return at


def test_tableau_avec_boutique_et_lien(appli_avec_offres):
    tableau = appli_avec_offres.table[-1].value
    assert list(tableau.columns) == ["Catégorie", "Composant", "Prix (€)", "Boutique", "Lien"]
    processeur = tableau[tableau["Catégorie"] == "Processeur"].iloc[0]
    assert processeur["Boutique"] == "TopAchat"
    assert processeur["Lien"].startswith("[Voir sur TopAchat](https://www.topachat.com/pages/")
    memoire = tableau[tableau["Catégorie"] == "Mémoire RAM"].iloc[0]
    assert memoire["Lien"].startswith("[Voir sur Amazon](https://www.amazon.fr/dp/")


def test_mention_et_prix_anciens_sous_le_total(appli_avec_offres):
    captions = [c.value for c in appli_avec_offres.caption]
    assert any(c.startswith("Prix relevés à la main entre le 01/01/2026 et le ") for c in captions)
    anciens = [c for c in captions if "peut avoir changé" in c]
    assert any(c.startswith("⚠️ Mémoire RAM : prix relevé il y a ") for c in anciens)
    assert not any("Processeur" in c for c in anciens)


def test_sans_offre_tirets_et_prix_du_catalogue(appli, monkeypatch):
    # Catalogue de base, sans aucune offre (indépendant de data/offres.csv)
    monkeypatch.setattr(ia, "proposer", lambda budget, profil, precisions="", contraintes=None: (
        meilleures_configs(ia._CATALOGUE_DE_BASE, budget, profil, 1)[0], "Explication de test."))
    jusqu_aux_precisions(appli)
    ecrire(appli, "non")
    tableau = appli.table[-1].value
    assert set(tableau["Boutique"]) == {"prix non vérifié"} and set(tableau["Lien"]) == {"—"}
    assert "Prix du catalogue, indicatifs." in [c.value for c in appli.caption]


PRIX_DEPASSES = "Certains prix viennent de notre catalogue et peuvent être dépassés."


def test_message_si_des_prix_ne_sont_pas_verifies(appli, catalogue_sans_offres):
    jusqu_aux_precisions(appli)
    ecrire(appli, "non")
    assert PRIX_DEPASSES in [c.value for c in appli.caption]


def test_pas_de_message_si_tous_les_prix_ont_une_offre(appli_avec_offres):
    assert PRIX_DEPASSES not in [c.value for c in appli_avec_offres.caption]


def test_la_puce_integree_garde_le_tiret(appli, catalogue_sans_offres):
    ecrire(appli, "600 €")
    ecrire(appli, "Bureautique")
    ecrire(appli, "non")
    tableau = appli.table[-1].value.set_index("Catégorie")
    assert tableau.loc["Carte graphique", "Composant"] == "Intégrée au processeur"
    assert tableau.loc["Carte graphique", "Boutique"] == "—"
    assert tableau.loc["Processeur", "Boutique"] == "prix non vérifié"


def test_budget_trop_bas_sans_aucune_carte_graphique_verifiee(appli, monkeypatch):
    """Aucun PC avec carte possible : Lucky ne parle que de la bureautique (pas de « None »)."""
    monkeypatch.setattr(ia, "BUDGET_MINIMUM", None)
    ecrire(appli, f"{ia.BUDGET_MINIMUM_SANS_CARTE - 1} €")
    dernier = textes_de_lucky(appli)[-1].replace("\u202f", "")
    assert not appli.exception
    assert f"{ia.BUDGET_MINIMUM_SANS_CARTE} €" in dernier
    assert "None" not in dernier and "avec une carte graphique" not in dernier
