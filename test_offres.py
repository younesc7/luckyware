"""Tests des offres des boutiques (data/offres.csv), sans réseau ni Ollama."""
import importlib.util
from datetime import date
from pathlib import Path

import pytest

from catalogue import (age_offre, appliquer_offres, charger_catalogue, charger_offres,
                       mention_prix, prix_anciens, est_un_exemple, lire_date,
                       lire_lignes_offres, lire_prix, verifier_offres)
from catalogue_exemple import CATALOGUE_EXEMPLE

CATALOGUE = CATALOGUE_EXEMPLE
AUJOURD_HUI = date(2026, 12, 21)


def ligne(**changements):
    base = {"id_composant": "gpu03", "boutique": "Amazon", "prix_eur": "449.99",
            "url": "https://www.amazon.fr/dp/B0TEST0000", "date_releve": "2026-12-15", "note": ""}
    return dict(base, **changements)


def test_le_vrai_fichier_offres_est_valide():
    """Si ce test échoue, lance verif_offres.py pour voir la ligne à corriger."""
    CATALOGUE = charger_catalogue()  # contrôle du vrai fichier : ids du vrai catalogue
    assert verifier_offres(lire_lignes_offres(), CATALOGUE) == []


def test_ligne_correcte_acceptee():
    assert verifier_offres([ligne()], CATALOGUE, AUJOURD_HUI) == []


def test_chaque_probleme_est_detecte_avec_son_numero_de_ligne():
    lignes = [
        ligne(),                                   # ligne 2 : correcte
        ligne(id_composant="gpu99"),               # ligne 3
        ligne(prix_eur="-5"),                      # ligne 4
        ligne(prix_eur="abc"),                     # ligne 5
        ligne(url="http://www.amazon.fr/dp/X"),    # ligne 6
        ligne(date_releve="21/12/2026"),           # ligne 7
        ligne(date_releve="2026-02-30"),           # ligne 8
        ligne(date_releve="2027-01-05"),           # ligne 9 : futur
        ligne(boutique=""),                        # ligne 10
    ]
    problemes = verifier_offres(lignes, CATALOGUE, AUJOURD_HUI)
    assert [p.split(" :")[0] for p in problemes] == [f"Ligne {n}" for n in range(3, 11)]
    assert "n'existe pas dans le catalogue" in problemes[0]
    assert "invalide" in problemes[1] and "invalide" in problemes[2]
    assert "https://" in problemes[3]
    assert "AAAA-MM-JJ" in problemes[4] and "AAAA-MM-JJ" in problemes[5]
    assert "futur" in problemes[6]
    assert "boutique" in problemes[7]


def test_les_lignes_d_exemple_sont_ignorees():
    exemple = ligne(id_composant="gpu99", url="pas un lien", note="exemple")
    assert est_un_exemple(exemple)
    assert est_un_exemple(ligne(note=" Exemple "))
    assert not est_un_exemple(ligne(note="promo"))
    assert verifier_offres([exemple], CATALOGUE, AUJOURD_HUI) == []


def test_prix_arrondi_a_l_euro_au_dessus():
    assert lire_prix("449.99") == 450
    assert lire_prix("449,01") == 450
    assert lire_prix("459") == 459
    assert lire_prix("99.90 €") == 100
    assert lire_prix("0") is None
    assert lire_prix("") is None


def test_lire_date():
    assert lire_date("2026-12-21") == date(2026, 12, 21)
    assert lire_date("21/12/2026") is None
    assert lire_date("2026-13-01") is None


def test_charger_offres_garde_les_lignes_valides(tmp_path):
    fichier = tmp_path / "offres.csv"
    fichier.write_text(
        "id_composant,boutique,prix_eur,url,date_releve,note\n"
        "gpu03,Amazon,449.99,https://www.amazon.fr/dp/B0TEST0000,2026-12-15,\n"
        "gpu03,TopAchat,459,https://www.topachat.com/pages/x.html,2026-12-10,promo\n"
        "cpu14,Amazon,99.90,https://www.amazon.fr/dp/B0TEST0001,2026-12-01,exemple\n"
        "gpu99,Amazon,100,https://www.amazon.fr/dp/B0TEST0002,2026-12-01,\n",
        encoding="utf-8",
    )
    offres = charger_offres(CATALOGUE, fichier, AUJOURD_HUI)
    assert list(offres) == ["gpu03"]
    assert [(o["boutique"], o["prix_eur"]) for o in offres["gpu03"]] == [("Amazon", 450),
                                                                         ("TopAchat", 459)]
    assert offres["gpu03"][0]["date_releve"] == date(2026, 12, 15)


def test_fichier_absent_aucune_offre(tmp_path):
    assert charger_offres(CATALOGUE, tmp_path / "absent.csv") == {}


# --- Prix utilisé par le moteur : la meilleure offre ---

def offre(prix, boutique="Amazon", jour=date(2026, 12, 15)):
    return {"boutique": boutique, "prix_eur": prix,
            "url": f"https://exemple.test/{boutique}", "date_releve": jour}


def composant(catalogue, categorie, id_composant):
    return next(c for c in catalogue[categorie] if c["id"] == id_composant)


def test_la_meilleure_offre_donne_le_prix():
    offres = {"gpu03": [offre(470, "TopAchat"), offre(440, "Amazon"), offre(455, "LDLC")]}
    avec_offres = appliquer_offres(CATALOGUE, offres)
    gpu = composant(avec_offres, "gpu", "gpu03")
    assert gpu["prix_eur"] == 440
    assert gpu["offre"]["boutique"] == "Amazon"
    assert gpu["prix_catalogue"] == composant(CATALOGUE, "gpu", "gpu03")["prix_eur"]


def test_a_prix_egal_l_offre_la_plus_recente():
    offres = {"gpu03": [offre(440, "Amazon", date(2026, 11, 1)),
                        offre(440, "TopAchat", date(2026, 12, 10))]}
    gpu = composant(appliquer_offres(CATALOGUE, offres), "gpu", "gpu03")
    assert gpu["offre"]["boutique"] == "TopAchat"


def test_composant_sans_offre_inchange():
    avec_offres = appliquer_offres(CATALOGUE, {"gpu03": [offre(440)]})
    assert composant(avec_offres, "cpu", "cpu14") == composant(CATALOGUE, "cpu", "cpu14")
    assert appliquer_offres(CATALOGUE, {}) == CATALOGUE


def test_le_catalogue_d_origine_n_est_pas_modifie():
    avant = composant(CATALOGUE, "gpu", "gpu03")["prix_eur"]
    appliquer_offres(CATALOGUE, {"gpu03": [offre(1)]})
    assert composant(CATALOGUE, "gpu", "gpu03")["prix_eur"] == avant
    assert "offre" not in composant(CATALOGUE, "gpu", "gpu03")


def test_le_moteur_utilise_le_prix_des_offres():
    from generateur import budget_minimum
    from regles import prix_total
    moins_cher = {c["id"]: [offre(max(1, c["prix_eur"] - 10))]
                  for composants in CATALOGUE.values() for c in composants}
    avec_offres = appliquer_offres(CATALOGUE, moins_cher)
    assert budget_minimum(avec_offres) < budget_minimum(CATALOGUE)
    from generateur import meilleures_configs
    config = meilleures_configs(avec_offres, 1000, "gaming", 1)[0]
    assert prix_total(config) == sum(c["offre"]["prix_eur"] for c in config.values())


@pytest.fixture
def moteur_reel(monkeypatch):
    """Le module ia tel que l'appli le charge : vrai catalogue et vraies offres."""
    import generateur
    monkeypatch.delenv("LUCKYWARE_OFFRES", raising=False)
    monkeypatch.setattr(generateur, "budget_minimum", lambda *args, **kwargs: 0)  # plus rapide
    spec = importlib.util.spec_from_file_location("ia_reel", Path(__file__).with_name("ia.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ia_utilise_le_catalogue_avec_offres(moteur_reel):
    ia, CATALOGUE = moteur_reel, charger_catalogue()
    assert ia.CATALOGUE == appliquer_offres(CATALOGUE, charger_offres(CATALOGUE))


# --- Ancienneté des prix et mention sous le total ---

def config_avec(offres_par_categorie):
    """Config de test : un composant par catégorie, avec les offres données."""
    ids = {"cpu": "cpu14", "carte_mere": "cm14", "ram": "ram01", "gpu": "gpu07",
           "alimentation": "psu01", "boitier": "box06", "stockage": "sto01",
           "refroidissement": "ref01"}
    offres = {ids[cat]: [o] for cat, o in offres_par_categorie.items()}
    catalogue = appliquer_offres(CATALOGUE, offres)
    return {cat: composant(catalogue, cat, i) for cat, i in ids.items()}


def test_age_offre():
    assert age_offre(date(2026, 12, 1), AUJOURD_HUI) == 20
    assert age_offre(AUJOURD_HUI, AUJOURD_HUI) == 0


def test_prix_ancien_au_dela_de_30_jours():
    config = config_avec({
        "gpu": offre(250, jour=date(2026, 11, 21)),   # 30 jours : pas encore ancien
        "cpu": offre(95, jour=date(2026, 11, 20)),    # 31 jours : ancien
        "ram": offre(40, jour=date(2026, 11, 22)),    # 29 jours
    })
    assert prix_anciens(config, AUJOURD_HUI) == [("cpu", 31)]


def test_mention_sans_offre():
    assert mention_prix(config_avec({})) == "Prix du catalogue, indicatifs."


def test_mention_une_seule_date():
    jour = date(2026, 12, 15)
    config = config_avec({cat: offre(50, jour=jour) for cat in
                          ("cpu", "carte_mere", "ram", "gpu", "alimentation", "boitier",
                           "stockage", "refroidissement")})
    assert mention_prix(config) == "Prix relevés à la main le 15/12/2026, indicatifs."


def test_mention_plusieurs_dates_et_pieces_sans_offre():
    config = config_avec({"gpu": offre(250, jour=date(2026, 12, 15)),
                          "cpu": offre(95, jour=date(2026, 12, 2))})
    assert mention_prix(config) == ("Prix relevés à la main entre le 02/12/2026 et le "
                                    "15/12/2026, indicatifs (prix du catalogue pour les "
                                    "pièces sans offre).")


# --- Vendeur : boutique ou tiers ---
from catalogue import colonnes_manquantes, est_un_tiers


def test_le_vrai_fichier_a_toutes_les_colonnes():
    assert colonnes_manquantes() == []


def test_colonne_vendeur_absente_signalee(tmp_path):
    fichier = tmp_path / "offres.csv"
    fichier.write_text("id_composant,boutique,prix_eur,url,date_releve,note\n", encoding="utf-8")
    assert colonnes_manquantes(fichier) == ["vendeur"]


def test_vendeur_boutique_ou_tiers_accepte():
    lignes = [ligne(vendeur="boutique"), ligne(vendeur=" Tiers ")]
    assert verifier_offres(lignes, CATALOGUE, AUJOURD_HUI) == []
    assert [est_un_tiers(l) for l in lignes] == [False, True]


def test_vendeur_vide_ou_inconnu_signale():
    lignes = [ligne(vendeur=""), ligne(vendeur=None), ligne(vendeur="INSTYLEANDJOY")]
    problemes = verifier_offres(lignes, CATALOGUE, AUJOURD_HUI)
    assert len(problemes) == 3
    assert all("vendeur" in p for p in problemes)


def test_le_moteur_ignore_les_vendeurs_tiers(tmp_path):
    fichier = tmp_path / "offres.csv"
    fichier.write_text(
        "id_composant,boutique,vendeur,prix_eur,url,date_releve,note\n"
        "gpu03,PcComponentes,tiers,100,https://www.pccomponentes.fr/a,2026-12-15,\n"
        "gpu03,TopAchat,boutique,459,https://www.topachat.com/b,2026-12-15,\n"
        "cpu14,PcComponentes,tiers,50,https://www.pccomponentes.fr/c,2026-12-15,\n"
        "cpu15,PcComponentes,,50,https://www.pccomponentes.fr/d,2026-12-15,\n",
        encoding="utf-8",
    )
    offres = charger_offres(CATALOGUE, fichier, AUJOURD_HUI)
    assert list(offres) == ["gpu03"]
    assert [o["boutique"] for o in offres["gpu03"]] == ["TopAchat"]


# --- Prix non vérifiés (composants sans offre) ---
from catalogue import prix_non_verifies
from regles import GPU_INTEGREE


def test_prix_non_verifies_liste_les_pieces_sans_offre():
    config = config_avec({"gpu": offre(250), "cpu": offre(95)})
    assert prix_non_verifies(config) == ["carte_mere", "ram", "alimentation", "boitier",
                                         "stockage", "refroidissement"]


def test_puce_integree_jamais_comptee_comme_prix_non_verifie():
    toutes = ("cpu", "carte_mere", "ram", "alimentation", "boitier", "stockage",
              "refroidissement")
    config = dict(config_avec({cat: offre(50) for cat in toutes}), gpu=GPU_INTEGREE)
    assert prix_non_verifies(config) == []
    assert "sans offre" not in mention_prix(config)


# --- Mode « prix vérifiés uniquement » ---
from catalogue import composants_sans_offre, garder_verifies

# Un petit PC complet par catégorie : assez pour monter une config, et rapide à calculer
PIECES_VERIFIEES = ("cpu14", "cm14", "ram01", "gpu07", "psu01", "box05", "sto01", "ref02")


def offres_pour(ids, prix=100):
    return {i: [offre(prix)] for i in ids}


def charger_ia(monkeypatch, offres, reglage=None):
    """Charge ia.py à neuf, comme l'appli, avec le catalogue d'exemple et ces offres."""
    import catalogue
    if reglage is None:
        monkeypatch.delenv("LUCKYWARE_PRIX_VERIFIES", raising=False)
    else:
        monkeypatch.setenv("LUCKYWARE_PRIX_VERIFIES", reglage)
    monkeypatch.setattr(catalogue, "charger_catalogue", lambda: CATALOGUE_EXEMPLE)
    monkeypatch.setattr(catalogue, "charger_offres", lambda *args, **kwargs: offres)
    spec = importlib.util.spec_from_file_location("ia_verifie", Path(__file__).with_name("ia.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ids_de(catalogue):
    return {c["id"] for composants in catalogue.values() for c in composants}


def test_garder_verifies_ne_garde_que_les_composants_avec_offre():
    avec_offres = appliquer_offres(CATALOGUE, offres_pour(["gpu03", "cpu14"]))
    verifies = garder_verifies(avec_offres)
    assert ids_de(verifies) == {"gpu03", "cpu14"}
    assert set(verifies) == set(CATALOGUE)           # les catégories vides restent présentes
    assert ids_de(avec_offres) == ids_de(CATALOGUE)  # le catalogue d'origine est intact


def test_composants_sans_offre():
    tous = ids_de(CATALOGUE)
    avec_offres = appliquer_offres(CATALOGUE, offres_pour(tous - {"gpu03", "cpu14"}))
    assert [(cat, c["id"]) for cat, c in composants_sans_offre(avec_offres)] == [
        ("cpu", "cpu14"), ("gpu", "gpu03")]
    assert composants_sans_offre(appliquer_offres(CATALOGUE, offres_pour(tous))) == []


def test_mode_actif_par_defaut(monkeypatch):
    ia = charger_ia(monkeypatch, offres_pour(PIECES_VERIFIEES))
    assert ia.PRIX_VERIFIES_UNIQUEMENT
    assert ids_de(ia.CATALOGUE) == set(PIECES_VERIFIEES)
    # Les minimums suivent : 8 pièces à 100 €, ou 7 sans carte graphique
    assert (ia.BUDGET_MINIMUM, ia.BUDGET_MINIMUM_SANS_CARTE) == (800, 700)


def test_le_reglage_non_coupe_le_mode(monkeypatch):
    import generateur
    monkeypatch.setattr(generateur, "budget_minimum", lambda *args, **kwargs: 0)  # plus rapide
    ia = charger_ia(monkeypatch, offres_pour(PIECES_VERIFIEES), reglage="non")
    assert not ia.PRIX_VERIFIES_UNIQUEMENT
    assert ids_de(ia.CATALOGUE) == ids_de(CATALOGUE)


def test_lucky_ne_propose_que_des_prix_verifies(monkeypatch):
    # cpu08 et gpu01 ont aussi une offre ; tout le reste du catalogue n'en a pas
    ia = charger_ia(monkeypatch, offres_pour(PIECES_VERIFIEES + ("cpu08", "gpu01")))
    monkeypatch.setattr(ia, "choisir", lambda budget, profil, precisions, candidates: candidates[0])
    monkeypatch.setattr(ia, "rediger_explication", lambda *args: "")
    for profil in ("gaming", "creation", "bureautique", "polyvalent"):
        config, _ = ia.proposer(5000, profil, contraintes={})
        assert prix_non_verifies(config) == []


def test_aucune_offre_message_clair_au_lieu_d_une_erreur(monkeypatch):
    ia = charger_ia(monkeypatch, {})
    assert ia.BUDGET_MINIMUM is None and ia.BUDGET_MINIMUM_SANS_CARTE is None
    config, message = ia.proposer(1500, "gaming", contraintes={})
    assert config is None
    assert "aucun PC complet" in message and "None" not in message


@pytest.mark.parametrize("categorie", list(CATALOGUE_EXEMPLE))
def test_une_categorie_vide_ne_fait_pas_planter_le_moteur(categorie):
    from generateur import budget_minimum, meilleures_configs
    verifies = garder_verifies(appliquer_offres(CATALOGUE, offres_pour(PIECES_VERIFIEES)))
    verifies[categorie] = []
    assert budget_minimum(verifies) is None
    assert meilleures_configs(verifies, 5000, "gaming") == []
    # Sans carte graphique vérifiée, la bureautique reste possible (puce intégrée)
    assert budget_minimum(verifies, gpu_integree=True) == (700 if categorie == "gpu" else None)
