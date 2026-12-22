from catalogue import trouver
from catalogue_exemple import CATALOGUE_EXEMPLE
from regles import (
    verifier_socket,
    verifier_ram,
    verifier_alimentation,
    verifier_boitier,
    verifier_refroidissement,
    valider_config,
    prix_total,
)

CATALOGUE = CATALOGUE_EXEMPLE


def comp(categorie, id_composant):
    return trouver(CATALOGUE, categorie, id_composant)


# Composants d'exemple fixes : copies d'anciennes pièces du catalogue. Les tests qui
# vérifient un chiffre précis les utilisent, pour ne pas dépendre de data/.
EXEMPLE_RTX_4070_SUPER = {
    "id": "exemple", "marque": "MSI", "fabricant": "Nvidia", "modele": "RTX 4070 Super Ventus 2X",
    "prix_eur": 600, "chipset": "RTX 4070 Super", "vram_go": 12, "tdp_w": 220,
    "longueur_mm": 242, "alim_conseillee_w": 650, "perf_score": 70,
}
EXEMPLE_RTX_5080_LONGUE = {
    "id": "exemple", "marque": "ASUS", "fabricant": "Nvidia", "modele": "ROG Strix RTX 5080",
    "prix_eur": 1300, "chipset": "RTX 5080", "vram_go": 16, "tdp_w": 360,
    "longueur_mm": 357, "alim_conseillee_w": 850, "perf_score": 90,
}
EXEMPLE_CARTE_MERE_AM4 = {
    "id": "exemple", "marque": "MSI", "modele": "B450 Tomahawk Max II", "prix_eur": 95,
    "socket": "AM4", "chipset": "B450", "type_ram": "DDR4", "slots_ram": 4, "format": "ATX",
    "m2_slots": 2,
}
EXEMPLE_ALIM_550W = {
    "id": "exemple", "marque": "Corsair", "modele": "CV550", "prix_eur": 55,
    "puissance_w": 550, "certification": "80+ Bronze", "modulaire": "non",
}


def test_socket_compatible():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm05")}
    assert verifier_socket(config) == []


def test_ryzen_am5_sur_carte_am4_refuse():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm01")}
    assert len(verifier_socket(config)) == 1




def faire_config(cpu, carte_mere, ram):
    return {
        "cpu": comp("cpu", cpu),
        "carte_mere": comp("carte_mere", carte_mere),
        "ram": comp("ram", ram),
    }


def test_ram_compatible():
    config = faire_config("cpu03", "cm05", "ram04")
    assert verifier_ram(config) == []


def test_ram_ddr5_sur_carte_ddr4_refusee():
    config = faire_config("cpu01", "cm01", "ram04")
    assert len(verifier_ram(config)) == 1


def test_cpu_ddr4_sur_carte_ddr5_refuse():
    config = faire_config("cpu01", "cm10", "ram04")
    assert len(verifier_ram(config)) == 1


def test_intel_12400f_accepte_ddr4_et_ddr5():
    assert verifier_ram(faire_config("cpu08", "cm10", "ram04")) == []
    assert verifier_ram(faire_config("cpu08", "cm08", "ram02")) == []



def faire_config_alim(cpu, gpu, alimentation):
    return {
        "cpu": comp("cpu", cpu),
        "gpu": comp("gpu", gpu),
        "alimentation": comp("alimentation", alimentation),
    }


def test_alimentation_suffisante():
    config = faire_config_alim("cpu03", "gpu04", "psu03")
    assert verifier_alimentation(config) == []


def test_rtx_5080_sur_alim_550w_refusee():
    config = faire_config_alim("cpu07", "gpu10", "psu01")
    assert len(verifier_alimentation(config)) == 2


def test_alim_sous_la_recommandation_du_gpu():
    config = faire_config_alim("cpu03", "gpu06", "psu02")
    assert len(verifier_alimentation(config)) == 1


def faire_config_boitier(carte_mere, gpu, refroidissement, boitier):
    return {
        "carte_mere": comp("carte_mere", carte_mere),
        "gpu": comp("gpu", gpu),
        "refroidissement": comp("refroidissement", refroidissement),
        "boitier": comp("boitier", boitier),
    }


def test_boitier_compatible():
    config = faire_config_boitier("cm05", "gpu05", "ref02", "box01")
    assert verifier_boitier(config) == []


def test_carte_atx_dans_boitier_matx_refusee():
    config = faire_config_boitier("cm05", "gpu01", "ref01", "box06")
    assert len(verifier_boitier(config)) == 1


def test_rtx_5080_trop_longue_pour_le_boitier_north():
    config = dict(faire_config_boitier("cm05", "gpu10", "ref02", "box04"),
                  gpu=EXEMPLE_RTX_5080_LONGUE)
    assert len(verifier_boitier(config)) == 1


def test_noctua_trop_haut_pour_le_nzxt_h5():
    config = faire_config_boitier("cm05", "gpu01", "ref04", "box02")
    assert len(verifier_boitier(config)) == 1


def faire_config_refroidissement(cpu, refroidissement):
    return {
        "cpu": comp("cpu", cpu),
        "refroidissement": comp("refroidissement", refroidissement),
    }


def test_refroidissement_compatible():
    config = faire_config_refroidissement("cpu03", "ref02")
    assert verifier_refroidissement(config) == []


def test_refroidisseur_trop_faible_pour_le_ryzen_9():
    config = faire_config_refroidissement("cpu07", "ref03")
    assert len(verifier_refroidissement(config)) == 1


def test_refroidisseur_socket_non_supporte():
    config = faire_config_refroidissement("cpu03", "ref01")
    config["refroidissement"] = dict(config["refroidissement"])
    config["refroidissement"]["sockets_supportes"] = ["AM4"]
    assert len(verifier_refroidissement(config)) == 1



CONFIG_VALIDE_IDS = {
    "cpu": "cpu03",
    "carte_mere": "cm05",
    "ram": "ram04",
    "gpu": "gpu05",
    "alimentation": "psu03",
    "boitier": "box01",
    "stockage": "sto01",
    "refroidissement": "ref02",
}


def config_complete(ids):
    return {cat: comp(cat, id_composant) for cat, id_composant in ids.items()}


def test_config_complete_valide():
    config = config_complete(CONFIG_VALIDE_IDS)
    assert valider_config(config) == []


def test_prix_total():
    config = config_complete(CONFIG_VALIDE_IDS)
    assert prix_total(config) == 1403


def test_config_pleine_d_erreurs():
    ids = dict(CONFIG_VALIDE_IDS)
    ids.update({
        "boitier": "box04",
        "refroidissement": "ref04",
    })
    config = dict(config_complete(ids), carte_mere=EXEMPLE_CARTE_MERE_AM4,
                  gpu=EXEMPLE_RTX_5080_LONGUE, alimentation=EXEMPLE_ALIM_550W)
    erreurs = valider_config(config)
    assert len(erreurs) == 6


def test_config_incomplete():
    ids = dict(CONFIG_VALIDE_IDS)
    del ids["gpu"]
    erreurs = valider_config(config_complete(ids))
    assert len(erreurs) == 1


def test_budget_respecte():
    config = config_complete(CONFIG_VALIDE_IDS)
    assert valider_config(config, budget=1500) == []


def test_budget_depasse():
    config = config_complete(CONFIG_VALIDE_IDS)
    assert len(valider_config(config, budget=1000)) == 1


# --- Puce graphique intégrée (PC sans carte graphique) ---
from regles import GPU_INTEGREE, est_gpu_integree, verifier_puce_graphique

CONFIG_BUREAUTIQUE_IDS = {
    "cpu": "cpu14",          # Core i3-12100, avec puce intégrée
    "carte_mere": "cm14",
    "ram": "ram01",
    "alimentation": "psu01",
    "boitier": "box06",
    "stockage": "sto01",
    "refroidissement": "ref01",
}


def config_sans_carte_graphique(cpu="cpu14", carte_mere="cm14"):
    ids = dict(CONFIG_BUREAUTIQUE_IDS, cpu=cpu, carte_mere=carte_mere)
    config = config_complete(ids)
    config["gpu"] = GPU_INTEGREE
    return config


def test_bureautique_sans_carte_graphique_valide():
    assert valider_config(config_sans_carte_graphique()) == []


def test_sans_carte_graphique_avec_processeur_sans_puce_integree_invalide():
    config = config_sans_carte_graphique(cpu="cpu08")  # Core i5-12400F : pas de puce
    erreurs = valider_config(config)
    assert len(erreurs) == 1
    assert "puce graphique intégrée" in erreurs[0]


def test_verifier_puce_graphique_ignore_les_vraies_cartes():
    config = config_complete(CONFIG_VALIDE_IDS)
    config["cpu"] = comp("cpu", "cpu08")  # sans puce, mais avec une vraie carte : OK
    assert verifier_puce_graphique(config) == []


def test_alimentation_et_boitier_marchent_sans_carte_graphique():
    config = config_sans_carte_graphique()
    assert verifier_alimentation(config) == []
    assert verifier_boitier(config) == []


def test_puce_integree_compte_0_euro():
    config = config_sans_carte_graphique()
    assert prix_total(config) == sum(
        comp(cat, i)["prix_eur"] for cat, i in CONFIG_BUREAUTIQUE_IDS.items()
    )


def test_est_gpu_integree():
    assert est_gpu_integree(GPU_INTEGREE)
    assert not est_gpu_integree(comp("gpu", "gpu01"))


# --- Processeurs K / KF : chipset B ou Z obligatoire ---
from regles import verifier_chipset, est_processeur_k


def cpu_et_carte(cpu, carte_mere):
    return {"cpu": comp("cpu", cpu), "carte_mere": comp("carte_mere", carte_mere)}


def test_processeur_k_sur_h610_refuse():
    erreurs = verifier_chipset(cpu_et_carte("cpu09", "cm14"))  # i5-14600K sur H610
    assert len(erreurs) == 1
    assert "chipset B ou Z" in erreurs[0]


def test_processeur_kf_sur_h610_refuse():
    config = cpu_et_carte("cpu09", "cm14")
    config["cpu"] = dict(config["cpu"], modele="Core i5-14600KF")
    assert len(verifier_chipset(config)) == 1


def test_processeur_k_sur_b760_et_z790_accepte():
    assert verifier_chipset(cpu_et_carte("cpu09", "cm09")) == []  # B760
    assert verifier_chipset(cpu_et_carte("cpu10", "cm11")) == []  # Z790
    assert verifier_chipset(cpu_et_carte("cpu11", "cm12")) == []  # Z890


def test_processeur_non_k_sur_h610_accepte():
    assert verifier_chipset(cpu_et_carte("cpu14", "cm14")) == []  # i3-12100
    assert verifier_chipset(cpu_et_carte("cpu08", "cm14")) == []  # i5-12400F


def test_est_processeur_k():
    assert est_processeur_k(comp("cpu", "cpu09"))       # Core i5-14600K
    assert est_processeur_k(comp("cpu", "cpu11"))       # Core Ultra 5 245K
    assert not est_processeur_k(comp("cpu", "cpu08"))   # Core i5-12400F
    assert not est_processeur_k(comp("cpu", "cpu06"))   # Ryzen 7 7800X3D


def test_config_complete_k_sur_h610_invalide():
    ids = dict(CONFIG_VALIDE_IDS, cpu="cpu09", carte_mere="cm14", ram="ram02", boitier="box06")
    erreurs = valider_config(config_complete(ids))
    assert len(erreurs) == 1
    assert "chipset B ou Z" in erreurs[0]


# --- Consommation estimée ---
from regles import consommation_estimee, CONSO_AUTRES_W


def test_consommation_estimee():
    config = dict(faire_config_alim("cpu03", "gpu04", "psu03"),
                  gpu=EXEMPLE_RTX_4070_SUPER)  # 65 W + 220 W + 100 W
    assert consommation_estimee(config) == 65 + 220 + CONSO_AUTRES_W


def test_consommation_estimee_sans_carte_graphique():
    config = config_sans_carte_graphique()  # i3-12100 : 60 W
    assert consommation_estimee(config) == 60 + CONSO_AUTRES_W
