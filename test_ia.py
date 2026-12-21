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
