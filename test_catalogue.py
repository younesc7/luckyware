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
