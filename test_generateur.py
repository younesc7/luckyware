from catalogue import charger_catalogue
from generateur import generer_configs, meilleures_configs, budget_minimum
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
