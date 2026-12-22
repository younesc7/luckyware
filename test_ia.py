import ia
from ia import proposer, message_budget_insuffisant, BUDGET_MINIMUM


# Ces tests n'appellent pas Ollama : quand le budget est trop bas,
# proposer() répond avant de demander quoi que ce soit à l'IA.


def test_budget_trop_bas_donne_le_budget_minimum():
    config, message = proposer(BUDGET_MINIMUM - 1, "gaming")
    assert config is None
    assert f"au moins {BUDGET_MINIMUM} €" in message


def test_message_budget_insuffisant_cite_le_minimum():
    assert f"{BUDGET_MINIMUM} €" in message_budget_insuffisant()


def test_message_clair_si_aucun_pc_possible(monkeypatch):
    monkeypatch.setattr(ia, "BUDGET_MINIMUM", None)
    message = message_budget_insuffisant()
    assert "None" not in message
    assert "aucun PC complet" in message


# --- Précisions : nettoyage, description, filtrage (sans Ollama) ---
from ia import nettoyer_contraintes, extraire_contraintes, decrire_contraintes, minimum_pour


def test_nettoyer_garde_les_valeurs_attendues():
    brut = {"marque_gpu": "nvidia", "marque_cpu": "Intel", "ram_min_go": 32}
    assert nettoyer_contraintes(brut) == {
        "marque_gpu": "Nvidia", "marque_cpu": "Intel", "ram_min_go": 32,
    }


def test_nettoyer_ignore_les_reponses_vides():
    brut = {"marque_gpu": "aucune", "marque_cpu": "aucune", "ram_min_go": 0}
    assert nettoyer_contraintes(brut) == {}


def test_nettoyer_ignore_les_valeurs_inventees():
    brut = {"marque_gpu": "Intel", "marque_cpu": "Apple", "ram_min_go": 1000}
    assert nettoyer_contraintes(brut) == {}
    assert nettoyer_contraintes({"ram_min_go": True}) == {}
    assert nettoyer_contraintes({"ram_min_go": "32"}) == {}
    assert nettoyer_contraintes("pas un dict") == {}
    assert nettoyer_contraintes(None) == {}


def test_extraire_sans_precisions_n_appelle_pas_ollama():
    assert extraire_contraintes("") == {}
    assert extraire_contraintes("   ") == {}
    assert extraire_contraintes(None) == {}


def test_decrire_contraintes():
    assert decrire_contraintes({"marque_gpu": "Nvidia"}) == "carte graphique Nvidia"
    assert decrire_contraintes(
        {"marque_gpu": "AMD", "marque_cpu": "Intel", "ram_min_go": 32}
    ) == "carte graphique AMD, processeur Intel, au moins 32 Go de RAM"
    assert decrire_contraintes({}) == ""
    assert decrire_contraintes(None) == ""


def test_minimum_pour_sans_contrainte_est_le_minimum_general():
    assert minimum_pour({}) == BUDGET_MINIMUM
    assert minimum_pour(None) == BUDGET_MINIMUM


def test_budget_trop_bas_avec_contrainte_donne_le_minimum_avec_contrainte():
    contraintes = {"marque_gpu": "Nvidia"}
    minimum = minimum_pour(contraintes)
    config, message = proposer(minimum - 1, "gaming", contraintes=contraintes)
    assert config is None
    assert f"au moins {minimum} €" in message
    assert "carte graphique Nvidia" in message


def test_contrainte_impossible_message_clair():
    config, message = proposer(5000, "gaming", contraintes={"ram_min_go": 128})
    assert config is None
    assert "Aucun PC du catalogue" in message
    assert "None" not in message


# --- Garde-fou « sans compromis » ---
from ia import retirer_sans_compromis, EXPLICATION_PAR_DEFAUT

POINTS = ["Mémoire DDR4 : plus ancienne que la DDR5, donc peu évolutive."]


def test_retire_la_phrase_sans_compromis_si_points_a_savoir():
    texte = "Le Ryzen 5 7600 est rapide. Tu joueras sans compromis en 1440p ! La RX 7600 suit bien."
    assert retirer_sans_compromis(texte, POINTS) == "Le Ryzen 5 7600 est rapide. La RX 7600 suit bien."


def test_retire_aussi_aucun_compromis_majuscules():
    texte = "Aucun compromis sur les performances. Ton budget est bien utilisé."
    assert retirer_sans_compromis(texte, POINTS) == "Ton budget est bien utilisé."


def test_garde_le_texte_sans_points_a_savoir():
    texte = "Une config sans compromis pour ton budget."
    assert retirer_sans_compromis(texte, []) == texte


def test_garde_le_texte_s_il_n_y_a_rien_a_retirer():
    texte = "C'est le meilleur compromis pour ton budget.  Tu pourras jouer en 1080p."
    assert retirer_sans_compromis(texte, POINTS) == texte


def test_phrase_par_defaut_si_tout_est_retire():
    texte = "Une config sans compromis ! Zéro compromis sur le jeu."
    assert retirer_sans_compromis(texte, POINTS) == EXPLICATION_PAR_DEFAUT


# --- Budget minimum selon l'usage ---
from ia import BUDGET_MINIMUM_SANS_CARTE


def test_minimum_bureautique_inferieur_au_minimum_gaming():
    assert minimum_pour(profil="bureautique") < minimum_pour(profil="gaming")


def test_minimum_par_usage():
    assert minimum_pour(profil="bureautique") == BUDGET_MINIMUM_SANS_CARTE
    for profil in ("gaming", "creation"):
        assert minimum_pour(profil=profil) == BUDGET_MINIMUM


def test_bureautique_avec_marque_de_carte_a_le_minimum_avec_carte():
    nvidia = {"marque_gpu": "Nvidia"}
    assert minimum_pour(nvidia, "bureautique") == minimum_pour(nvidia, "gaming")


def test_message_d_echec_donne_le_minimum_de_l_usage():
    minimum = minimum_pour(profil="bureautique")
    config, message = proposer(minimum - 1, "bureautique", contraintes={})
    assert config is None
    assert message.startswith("Pour de la bureautique")
    assert f"au moins {minimum} €" in message

    config, message = proposer(BUDGET_MINIMUM - 1, "gaming", contraintes={})
    assert message.startswith("Pour du gaming")
    assert f"au moins {BUDGET_MINIMUM} €" in message


# --- PC sans carte graphique et processeur d'entrée de gamme ---
from catalogue import trouver
from catalogue_exemple import CATALOGUE_EXEMPLE
from regles import GPU_INTEGREE
from ia import points_attention, decrire_composant, retirer_cartes_inventees, EXPLICATION_SANS_CARTE

_CAT = CATALOGUE_EXEMPLE


def _config(cpu, gpu):
    ids = {"cpu": cpu, "carte_mere": "cm14", "ram": "ram02", "alimentation": "psu01",
           "boitier": "box06", "stockage": "sto01", "refroidissement": "ref01"}
    config = {cat: trouver(_CAT, cat, i) for cat, i in ids.items()}
    config["gpu"] = GPU_INTEGREE if gpu is None else trouver(_CAT, "gpu", gpu)
    return config


ENTREE_DE_GAMME = ("Processeur d'entrée de gamme : suffisant pour débuter, limitant dans "
                   "les jeux et le montage récents.")


def test_point_processeur_4_coeurs_pour_les_usages_exigeants():
    config = _config("cpu14", "gpu07")  # Core i3-12100 : 4 cœurs
    for profil in ("gaming", "creation", "polyvalent"):
        assert ENTREE_DE_GAMME in points_attention(config, profil)


def test_pas_de_point_4_coeurs_en_bureautique_ni_avec_6_coeurs():
    assert ENTREE_DE_GAMME not in points_attention(_config("cpu14", None), "bureautique")
    assert ENTREE_DE_GAMME not in points_attention(_config("cpu15", "gpu07"), "gaming")
    assert ENTREE_DE_GAMME not in points_attention(_config("cpu14", "gpu07"))


def test_point_pas_de_carte_graphique():
    points = points_attention(_config("cpu14", None), "bureautique")
    assert any(p.startswith("Pas de carte graphique") for p in points)
    assert not any(p.startswith("Pas de carte graphique")
                   for p in points_attention(_config("cpu14", "gpu07"), "gaming"))


def test_decrire_la_puce_integree_pour_l_ia():
    assert "intégrée au processeur (0 €)" in decrire_composant(GPU_INTEGREE)


def test_retire_les_cartes_inventees_sans_carte_graphique():
    texte = "Le Core i3-12100 suffit pour tes mails. La RTX 4060 gère tes vidéos. Il est silencieux."
    assert retirer_cartes_inventees(texte, _config("cpu14", None)) == \
        "Le Core i3-12100 suffit pour tes mails. Il est silencieux."


def test_garde_les_cartes_quand_il_y_en_a_une():
    texte = "La RX 7600 gère bien le 1080p."
    assert retirer_cartes_inventees(texte, _config("cpu14", "gpu07")) == texte


def test_phrase_par_defaut_si_tout_parle_de_carte():
    texte = "Une Radeon intégrée très puissante ! Comme une GTX 1650."
    assert retirer_cartes_inventees(texte, _config("cpu14", None)) == EXPLICATION_SANS_CARTE


def test_retire_aussi_les_equivalents_de_sans_compromis():
    texte = ("Le Ryzen 5 8500G suffit pour tes mails. Tu obtiens le meilleur compromis "
             "possible sans aucun défaut caché. Aucun problème pour tes vidéos.")
    assert retirer_sans_compromis(texte, POINTS) == "Le Ryzen 5 8500G suffit pour tes mails."


# --- Raisons du choix (calculées par le code, sans Ollama) ---
from ia import raisons_du_choix, marge_alimentation
from regles import prix_total


def _raisons(config, budget, profil, contraintes=None):
    return dict(raisons_du_choix(config, budget, profil, contraintes))


def test_raisons_rangees_par_categorie():
    categories = [c for c, _ in raisons_du_choix(_config("cpu15", "gpu03"), 1000, "gaming")]
    assert categories == ["carte graphique", "processeur", "mémoire", "alimentation", "budget"]


def test_part_du_budget_donnee_a_la_carte_graphique():
    config = _config("cpu15", "gpu03")  # RTX 5060 Ti à 450 €
    part = round(100 * 450 / prix_total(config))
    assert _raisons(config, 1000, "gaming")["carte graphique"] == (
        f"La RTX 5060 Ti représente {part} % du prix : en jeu, c'est la pièce qui compte le plus.")


def test_chaque_usage_a_sa_justification():
    config = _config("cpu15", "gpu03")
    textes = {p: _raisons(config, 1000, p)["carte graphique"]
              for p in ("gaming", "creation", "polyvalent")}
    assert "montage et les rendus" in textes["creation"]
    assert "au jeu comme au montage" in textes["polyvalent"]
    assert len(set(textes.values())) == 3
    assert "utiles pour le montage" in _raisons(config, 1000, "creation")["processeur"]


def test_raison_processeur_et_memoire():
    raisons = _raisons(_config("cpu15", "gpu03"), 1000, "creation")
    assert raisons["processeur"].startswith("Le Core i5-12400 a 6 cœurs / 12 threads")
    assert raisons["mémoire"] == "32 Go de RAM : le niveau conseillé pour le montage."
    config = _config("cpu14", None)
    config["ram"] = trouver(_CAT, "ram", "ram01")  # 16 Go
    assert _raisons(config, 1000, "gaming")["mémoire"] == "16 Go de RAM : suffisant pour jouer aujourd'hui."


def test_raison_puce_integree_en_bureautique():
    raisons = _raisons(_config("cpu14", None), 600, "bureautique")
    assert raisons["carte graphique"].startswith("Pas de carte graphique")
    assert "moins cher, plus silencieux" in raisons["carte graphique"]


def test_raison_contraintes_respectees():
    contraintes = {"marque_gpu": "Nvidia", "ram_min_go": 32}
    raisons = raisons_du_choix(_config("cpu15", "gpu03"), 1000, "gaming", contraintes)
    assert raisons[0] == ("contraintes",
                          "Carte graphique Nvidia, au moins 32 Go de RAM, comme tu l'as demandé.")


def test_raison_alimentation_et_budget():
    config = _config("cpu14", None)  # 550 W pour 160 W estimés
    total = prix_total(config)
    raisons = _raisons(config, total + 40, "bureautique")
    assert raisons["alimentation"] == ("L'alimentation de 550 W couvre les 160 W estimés, "
                                       "avec une marge confortable.")
    assert raisons["budget"] == f"Il te reste 40 € sur ton budget de {total + 40} €."
    assert _raisons(config, total, "bureautique")["budget"] == (
        f"Ton budget de {total} € est utilisé en entier.")


# Carte d'exemple fixe (copie d'une ancienne carte du catalogue) : 263 W
EXEMPLE_RX_7800_XT = {
    "id": "exemple", "marque": "Sapphire", "fabricant": "AMD", "modele": "Pulse RX 7800 XT",
    "prix_eur": 500, "chipset": "RX 7800 XT", "vram_go": 16, "tdp_w": 263,
    "longueur_mm": 280, "alim_conseillee_w": 700, "perf_score": 68,
}


def test_marge_alimentation():
    avec_carte = dict(_config("cpu15", "gpu08"), gpu=EXEMPLE_RX_7800_XT)
    assert marge_alimentation(_config("cpu14", None)) == (160, "marge confortable")
    assert marge_alimentation(avec_carte) == (428, "marge suffisante")


# --- Explication : garde-fou (sans Ollama) ---
import pytest
from ia import (verifier_explication, explication_de_secours, noms_cites, nombres_cites,
                MAX_MOTS_EXPLICATION)

GAMING = _config("cpu15", "gpu03")   # Core i5-12400 + RTX 5060 Ti, alimentation Corsair
BUREAU = _config("cpu14", None)      # Core i3-12100, puce intégrée
RAISONS = raisons_du_choix(GAMING, 1000, "gaming")
SECOURS = explication_de_secours(RAISONS)
PART = round(100 * 450 / prix_total(GAMING))
RESTE = 1000 - prix_total(GAMING)
BONNE = (f"Ta RTX 5060 Ti prend {PART} % du prix, car en jeu c'est la pièce qui compte le plus. "
         f"Avec 32 Go de RAM, tu es à l'aise, et il te reste {RESTE} €.")


def test_version_de_secours_met_les_raisons_bout_a_bout():
    assert SECOURS == " ".join(texte for _, texte in RAISONS)
    assert SECOURS.startswith("La RTX 5060 Ti représente")


def test_explication_correcte_gardee():
    assert verifier_explication(BONNE, RAISONS, GAMING, []) == BONNE
    assert verifier_explication(f"« {BONNE} »", RAISONS, GAMING, []) == BONNE


@pytest.mark.parametrize("texte", [
    f"Ta RTX 5060 Ti prend {PART} % du prix et tient le 1440p.",        # chiffre absent
    "Ton Ryzen et ta RTX 5060 Ti forment un duo équilibré pour jouer.",  # famille absente
    "Ta carte prend une bonne part du prix, et l'alimentation Corsair suit.",  # marque absente
    "Ta RTX 4070 prend une bonne part du prix.",                        # modèle et chiffre absents
])
def test_fait_absent_des_raisons_donne_la_version_de_secours(texte):
    assert verifier_explication(texte, RAISONS, GAMING, []) == SECOURS


@pytest.mark.parametrize("texte", [
    "Une config pour jouer à tous les jeux en ultra.",
    "Une config fluide pour tes parties en ligne.",
    "Une config qui affiche beaucoup d'images par seconde.",
    "Une config pour jouer en 4K tranquillement.",
])
def test_promesse_de_performance_donne_la_version_de_secours(texte):
    assert verifier_explication(texte, RAISONS, GAMING, []) == SECOURS


def test_vouvoiement_donne_la_version_de_secours():
    texte = "Ta config est équilibrée pour vos parties, dans votre budget."
    assert verifier_explication(texte, RAISONS, GAMING, []) == SECOURS


def test_trop_longue_ou_trop_de_phrases():
    longue = " ".join(["mot"] * (MAX_MOTS_EXPLICATION + 1)) + "."
    assert verifier_explication(longue, RAISONS, GAMING, []) == SECOURS
    juste = " ".join(["mot"] * MAX_MOTS_EXPLICATION) + "."
    assert verifier_explication(juste, RAISONS, GAMING, []) == juste
    quatre = "Une phrase. Deux phrases. Trois phrases. Quatre phrases."
    assert verifier_explication(quatre, RAISONS, GAMING, []) == SECOURS


def test_explication_vide():
    assert verifier_explication("", RAISONS, GAMING, []) == SECOURS
    assert verifier_explication(None, RAISONS, GAMING, []) == SECOURS


def test_anciens_garde_fous_valables_pour_l_explication():
    texte = "Une config sans compromis pour jouer sereinement."
    assert verifier_explication(texte, RAISONS, GAMING, POINTS) == SECOURS
    assert verifier_explication(texte, RAISONS, GAMING, []) == texte
    raisons = raisons_du_choix(BUREAU, 600, "bureautique")
    texte = "Une config économique, avec une Radeon discrète pour tes vidéos."
    assert verifier_explication(texte, raisons, BUREAU, []) == explication_de_secours(raisons)


def test_noms_et_nombres_cites():
    assert noms_cites("Ta RTX 5060 Ti et ton Core i5-12400") >= {"rtx", "core i5", "core i5-12400"}
    assert noms_cites("Une config équilibrée pour jouer.") == set()
    assert nombres_cites("Il te reste 1 200 € et 32 Go.") == {"1200", "32"}


# --- « En bref » : ce que le tableau ne montre pas ---
from ia import en_bref


def test_en_bref_quatre_points():
    points = dict(en_bref(GAMING, 1000))
    assert list(points) == ["Processeur", "Carte graphique", "Alimentation", "Budget"]
    assert points["Processeur"] == "6 cœurs / 12 threads"
    assert points["Carte graphique"] == "16 Go de mémoire vidéo"
    assert points["Budget"] == f"il te reste {RESTE} €"


def test_en_bref_sans_nom_de_modele():
    for config in (GAMING, BUREAU):
        texte = " ".join(t for _, t in en_bref(config, 1000))
        assert noms_cites(texte) == set()


def test_en_bref_puce_integree_alimentation_et_budget_entier():
    points = dict(en_bref(BUREAU, prix_total(BUREAU)))
    assert points["Carte graphique"] == "intégrée au processeur"
    assert points["Alimentation"] == "550 W pour environ 160 W estimés (marge confortable)"
    assert points["Budget"] == "utilisé en entier"


# --- Le budget n'est plus envoyé à l'IA : aucun montant en euros dans l'explication ---
from ia import raisons_pour_l_ia, montants_en_euros

RAISONS_IA = raisons_pour_l_ia(GAMING, 1000, "gaming", {"marque_gpu": "Nvidia"})
SECOURS_IA = explication_de_secours(RAISONS_IA)


def test_raisons_pour_l_ia_sans_le_budget():
    categories = [c for c, _ in RAISONS_IA]
    assert "budget" not in categories
    assert categories == ["contraintes", "carte graphique", "processeur", "mémoire", "alimentation"]
    assert montants_en_euros(SECOURS_IA) == []


def test_montant_en_euros_refuse_dans_l_explication():
    for montant in (f"{RESTE} €", f"{RESTE}€", "1 200 €", "75 euros"):
        texte = f"Ta RTX 5060 Ti prend {PART} % du prix, et il te reste {montant}."
        assert verifier_explication(texte, RAISONS_IA, GAMING, []) == SECOURS_IA


def test_explication_sans_montant_gardee():
    texte = (f"Ta RTX 5060 Ti prend {PART} % du prix, car en jeu c'est la pièce qui compte "
             "le plus. Avec 32 Go de RAM, tu es à l'aise.")
    assert verifier_explication(texte, RAISONS_IA, GAMING, []) == texte


def test_montants_en_euros():
    assert montants_en_euros("Il te reste 75 € et 1 200 euros.") == ["75 €", "1 200 euros"]
    assert montants_en_euros("Ta carte prend 40 % du prix.") == []


# --- Lucky parle à la première personne ---

def test_lucky_a_la_troisieme_personne_refuse():
    texte = f"Lucky a choisi ta RTX 5060 Ti, qui prend {PART} % du prix."
    assert verifier_explication(texte, RAISONS_IA, GAMING, []) == SECOURS_IA


def test_premiere_personne_acceptee():
    texte = (f"Je t'ai mis une RTX 5060 Ti, qui prend {PART} % du prix : en jeu, c'est la pièce "
             "qui compte le plus. J'ai ajouté 32 Go de RAM pour que tu sois à l'aise.")
    assert verifier_explication(texte, RAISONS_IA, GAMING, []) == texte
