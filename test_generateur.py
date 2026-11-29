from catalogue import charger_catalogue
from generateur import generer_configs, meilleures_configs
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