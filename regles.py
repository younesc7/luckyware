def verifier_socket(config):
    erreurs = []
    cpu = config["cpu"]
    carte = config["carte_mere"]
    if cpu["socket"] != carte["socket"]:
        erreurs.append(
            f"Socket incompatible : le processeur {cpu['modele']} est en "
            f"{cpu['socket']} mais la carte mère {carte['modele']} est en "
            f"{carte['socket']}."
        )
    return erreurs


def verifier_ram(config):
    erreurs = []
    cpu = config["cpu"]
    carte = config["carte_mere"]
    ram = config["ram"]
    if carte["type_ram"] not in cpu["type_ram"]:
        erreurs.append(
            f"Le processeur {cpu['modele']} ne gère pas la {carte['type_ram']} "
            f"de la carte mère {carte['modele']}."
        )
    if ram["type_ram"] != carte["type_ram"]:
        erreurs.append(
            f"RAM incompatible : {ram['modele']} est en {ram['type_ram']} "
            f"mais la carte mère {carte['modele']} est en {carte['type_ram']}."
        )
    if ram["nb_barrettes"] > carte["slots_ram"]:
        erreurs.append(
            f"Pas assez de slots RAM : {ram['nb_barrettes']} barrettes pour "
            f"{carte['slots_ram']} slots sur {carte['modele']}."
        )
    return erreurs

CONSO_AUTRES_W = 100
MARGE_ALIM = 1.2

def verifier_alimentation(config):
    erreurs = []
    cpu = config["cpu"]
    gpu = config["gpu"]
    alim = config["alimentation"]
    conso = cpu["tdp_w"] + gpu["tdp_w"] + CONSO_AUTRES_W
    minimum = conso * MARGE_ALIM
    if alim["puissance_w"] < minimum:
        erreurs.append(
            f"Alimentation trop faible : consommation estimée {conso} W "
            f"(avec marge : {round(minimum)} W minimum), mais "
            f"{alim['modele']} ne fait que {alim['puissance_w']} W."
        )
    if alim["puissance_w"] < gpu["alim_conseillee_w"]:
        erreurs.append(
            f"{gpu['modele']} demande une alimentation de "
            f"{gpu['alim_conseillee_w']} W minimum, mais {alim['modele']} "
            f"fait {alim['puissance_w']} W."
        )
    return erreurs