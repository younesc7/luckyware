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