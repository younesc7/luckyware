from catalogue import charger_catalogue
from generateur import (
    generer_configs, meilleures_configs, budget_minimum, filtrer_catalogue,
)
from regles import valider_config, prix_total

CATALOGUE = charger_catalogue()


def test_toutes_les_configs_sont_valides_et_sous_le_budget():
    configs = generer_configs(CATALOGUE, 1200)
    assert len(configs) > 0
    for config in configs:
        assert valider_config(config, 1200) == []


def test_budget_trop_bas_donne_aucune_config():
    assert generer_configs(CATALOGUE, 300) == []


def test_meilleures_configs_sont_distinctes():
    resultats = meilleures_configs(CATALOGUE, 1200, "gaming", nombre=3)
    assert len(resultats) == 3
    paires = {(c["cpu"]["id"], c["gpu"]["id"]) for c in resultats}
    assert len(paires) == 3


def test_bureautique_moins_chere_que_gaming():
    gaming = meilleures_configs(CATALOGUE, 1200, "gaming", nombre=1)[0]
    bureau = meilleures_configs(CATALOGUE, 1200, "bureautique", nombre=1)[0]
    assert prix_total(bureau) < prix_total(gaming)

def test_les_candidates_couvrent_plusieurs_plateformes():
    resultats = meilleures_configs(CATALOGUE, 1500, "gaming", nombre=4)
    plateformes = {
        (c["carte_mere"]["socket"], c["carte_mere"]["type_ram"]) for c in resultats
    }
    assert len(plateformes) >= 3


# --- budget_minimum ---

MINIMUM = budget_minimum(CATALOGUE)


def test_budget_minimum_est_le_prix_d_une_config_valide():
    configs = generer_configs(CATALOGUE, MINIMUM)
    assert len(configs) > 0
    assert any(
        prix_total(c) == MINIMUM and valider_config(c, MINIMUM) == [] for c in configs
    )


def test_budget_egal_au_minimum_donne_une_config_pour_chaque_usage():
    for profil in ("gaming", "creation", "bureautique"):
        assert len(meilleures_configs(CATALOGUE, MINIMUM, profil, nombre=1)) == 1


def test_un_euro_sous_le_minimum_ne_donne_aucune_config():
    assert generer_configs(CATALOGUE, MINIMUM - 1) == []


def test_budget_minimum_sans_config_possible_renvoie_none():
    catalogue_sans_gpu = dict(CATALOGUE, gpu=[])
    assert budget_minimum(catalogue_sans_gpu) is None


# --- filtrer_catalogue (les contraintes sont données directement, sans Ollama) ---


def test_filtre_nvidia_ne_donne_que_des_cartes_nvidia():
    catalogue = filtrer_catalogue(CATALOGUE, {"marque_gpu": "Nvidia"})
    configs = generer_configs(catalogue, 1500)
    assert len(configs) > 0
    assert all(c["gpu"]["fabricant"] == "Nvidia" for c in configs)


def test_filtre_amd_ne_donne_que_des_cartes_amd():
    catalogue = filtrer_catalogue(CATALOGUE, {"marque_gpu": "AMD"})
    configs = generer_configs(catalogue, 1500)
    assert len(configs) > 0
    assert all(c["gpu"]["fabricant"] == "AMD" for c in configs)


def test_filtre_intel_ne_donne_que_des_processeurs_intel():
    catalogue = filtrer_catalogue(CATALOGUE, {"marque_cpu": "Intel"})
    configs = generer_configs(catalogue, 1500)
    assert len(configs) > 0
    assert all(c["cpu"]["marque"] == "Intel" for c in configs)


def test_filtre_ram_minimum():
    catalogue = filtrer_catalogue(CATALOGUE, {"ram_min_go": 32})
    configs = generer_configs(catalogue, 1500)
    assert len(configs) > 0
    assert all(c["ram"]["capacite_go"] >= 32 for c in configs)


def test_plusieurs_contraintes_ensemble():
    contraintes = {"marque_gpu": "Nvidia", "marque_cpu": "Intel", "ram_min_go": 32}
    for config in meilleures_configs(filtrer_catalogue(CATALOGUE, contraintes), 2000, "gaming"):
        assert config["gpu"]["fabricant"] == "Nvidia"
        assert config["cpu"]["marque"] == "Intel"
        assert config["ram"]["capacite_go"] >= 32


def test_sans_contrainte_le_catalogue_ne_change_pas():
    assert filtrer_catalogue(CATALOGUE, {}) == CATALOGUE
    assert filtrer_catalogue(CATALOGUE, None) == CATALOGUE
    assert filtrer_catalogue(CATALOGUE, {"marque_gpu": None, "ram_min_go": None}) == CATALOGUE


def test_le_catalogue_d_origine_n_est_pas_modifie():
    nb_gpu = len(CATALOGUE["gpu"])
    filtrer_catalogue(CATALOGUE, {"marque_gpu": "AMD"})
    assert len(CATALOGUE["gpu"]) == nb_gpu


def test_contrainte_impossible_donne_un_minimum_none():
    assert budget_minimum(filtrer_catalogue(CATALOGUE, {"ram_min_go": 128})) is None


def test_minimum_avec_contrainte_au_moins_egal_au_minimum_general():
    nvidia = budget_minimum(filtrer_catalogue(CATALOGUE, {"marque_gpu": "Nvidia"}))
    assert nvidia is not None
    assert nvidia >= MINIMUM
    assert len(generer_configs(filtrer_catalogue(CATALOGUE, {"marque_gpu": "Nvidia"}), nvidia)) > 0
