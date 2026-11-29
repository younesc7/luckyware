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


def verifier_boitier(config):
    erreurs = []
    carte = config["carte_mere"]
    gpu = config["gpu"]
    refroidissement = config["refroidissement"]
    boitier = config["boitier"]
    if carte["format"] not in boitier["formats_supportes"]:
        erreurs.append(
            f"Le boîtier {boitier['modele']} n'accepte pas le format "
            f"{carte['format']} de la carte mère {carte['modele']}."
        )
    if gpu["longueur_mm"] > boitier["gpu_max_mm"]:
        erreurs.append(
            f"{gpu['modele']} fait {gpu['longueur_mm']} mm mais le boîtier "
            f"{boitier['modele']} accepte {boitier['gpu_max_mm']} mm maximum."
        )
    if refroidissement["hauteur_mm"] > boitier["cooler_max_mm"]:
        erreurs.append(
            f"{refroidissement['modele']} fait {refroidissement['hauteur_mm']} mm "
            f"de haut mais le boîtier {boitier['modele']} accepte "
            f"{boitier['cooler_max_mm']} mm maximum."
        )
    return erreurs


def verifier_refroidissement(config):
    erreurs = []
    cpu = config["cpu"]
    refroidissement = config["refroidissement"]
    if cpu["socket"] not in refroidissement["sockets_supportes"]:
        erreurs.append(
            f"{refroidissement['modele']} ne supporte pas le socket "
            f"{cpu['socket']} de {cpu['modele']}."
        )
    if cpu["tdp_w"] > refroidissement["tdp_max_w"]:
        erreurs.append(
            f"{refroidissement['modele']} dissipe {refroidissement['tdp_max_w']} W "
            f"maximum, insuffisant pour {cpu['modele']} ({cpu['tdp_w']} W)."
        )
    return erreurs


CATEGORIES_OBLIGATOIRES = [
    "cpu", "carte_mere", "ram", "gpu",
    "alimentation", "boitier", "stockage", "refroidissement",
]


def valider_config(config, budget=None):
    manquantes = [c for c in CATEGORIES_OBLIGATOIRES if c not in config]
    if manquantes:
        return [f"Composants manquants : {', '.join(manquantes)}."]
    erreurs = []
    erreurs += verifier_socket(config)
    erreurs += verifier_ram(config)
    erreurs += verifier_alimentation(config)
    erreurs += verifier_boitier(config)
    erreurs += verifier_refroidissement(config)
    if budget is not None:
        erreurs += verifier_budget(config, budget)
    return erreurs


def prix_total(config):
    return sum(composant["prix_eur"] for composant in config.values())



def verifier_budget(config, budget):
    total = prix_total(config)
    if total > budget:
        return [f"Budget dépassé : total de {total} € pour un budget de {budget} €."]
    return []