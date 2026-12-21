from catalogue import charger_catalogue

CATALOGUE = charger_catalogue()


def test_chaque_carte_graphique_a_un_fabricant_connu():
    for gpu in CATALOGUE["gpu"]:
        assert gpu["fabricant"] in ("Nvidia", "AMD"), gpu["modele"]


def test_fabricant_coherent_avec_le_chipset():
    for gpu in CATALOGUE["gpu"]:
        if gpu["chipset"].startswith("RTX"):
            assert gpu["fabricant"] == "Nvidia", gpu["modele"]
        if gpu["chipset"].startswith("RX"):
            assert gpu["fabricant"] == "AMD", gpu["modele"]


def test_les_processeurs_avec_puce_integree_sont_marques_oui_ou_non():
    for cpu in CATALOGUE["cpu"]:
        assert cpu["igpu"] in ("oui", "non"), cpu["modele"]


def test_il_existe_des_processeurs_avec_puce_integree_sur_am5_et_lga1700():
    sockets = {c["socket"] for c in CATALOGUE["cpu"] if c["igpu"] == "oui" and c["prix_eur"] <= 150}
    assert {"AM5", "LGA1700"} <= sockets


def test_chaque_processeur_a_une_carte_mere_compatible():
    for cpu in CATALOGUE["cpu"]:
        assert any(
            carte["socket"] == cpu["socket"] and carte["type_ram"] in cpu["type_ram"]
            for carte in CATALOGUE["carte_mere"]
        ), cpu["modele"]
