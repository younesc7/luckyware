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