from regles import (
    valider_config,
    prix_total,
    verifier_socket,
    verifier_chipset,
    verifier_ram,
    verifier_alimentation,
    GPU_INTEGREE,
    est_gpu_integree,
)

PROFILS = {
        "gaming": {"cpu": 0.35, "gpu": 0.65, "ram": 0.10, "prix": 0.05},
    "creation": {"cpu": 0.50, "gpu": 0.30, "ram": 0.20, "prix": 0.05},
    "bureautique": {"cpu": 0.30, "gpu": 0.05, "ram": 0.10, "prix": 0.55},
    # Un peu de jeu, un peu de montage, de la bureautique : à peu près la moyenne
    # de gaming et création, avec un peu plus de poids sur le prix (la partie
    # bureautique n'a pas besoin de puissance).
    "polyvalent": {"cpu": 0.40, "gpu": 0.45, "ram": 0.15, "prix": 0.10},
}


# Usages pour lesquels un PC sans carte graphique (puce intégrée) a du sens
PROFILS_GPU_FACULTATIVE = ("bureautique",)


def gpu_integree_permise(profil, contraintes=None):
    """Peut-on proposer un PC sans carte graphique ?

    Oui pour la bureautique, sauf si l'utilisateur a demandé une marque de
    carte graphique (Nvidia, AMD) : il veut alors une vraie carte.
    """
    return profil in PROFILS_GPU_FACULTATIVE and not (contraintes or {}).get("marque_gpu")


def completer(catalogue, base, budget):
    meilleure = None
    for refroidissement in catalogue["refroidissement"]:
        for boitier in catalogue["boitier"]:
            config = dict(base, refroidissement=refroidissement, boitier=boitier)
            if valider_config(config, budget):
                continue
            if meilleure is None or prix_total(config) < prix_total(meilleure):
                meilleure = config
    return meilleure


def generer_configs(catalogue, budget, gpu_integree=False):
    """Toutes les configs valides dans le budget.

    gpu_integree=True ajoute la possibilité « pas de carte graphique » (puce
    intégrée au processeur). Par défaut, chaque config a une vraie carte.
    """
    gpus = list(catalogue["gpu"]) + ([GPU_INTEGREE] if gpu_integree else [])
    stockage = min(
        (
            s
            for s in catalogue["stockage"]
            if s["capacite_go"] >= 1000 and s["type"] in ("NVMe", "SATA")
        ),
        key=lambda s: s["prix_eur"],
        default=None,
    )
    if stockage is None:  # aucun SSD d'au moins 1 To : aucun PC complet possible
        return []
    configs = []
    for cpu in catalogue["cpu"]:
        for carte in catalogue["carte_mere"]:
            if verifier_socket({"cpu": cpu, "carte_mere": carte}) or verifier_chipset(
                {"cpu": cpu, "carte_mere": carte}
            ):
                continue
            for ram in catalogue["ram"]:
                if verifier_ram({"cpu": cpu, "carte_mere": carte, "ram": ram}):
                    continue
                for gpu in gpus:
                    if est_gpu_integree(gpu) and cpu["igpu"] != "oui":
                        continue
                    for alim in catalogue["alimentation"]:
                        if verifier_alimentation(
                            {"cpu": cpu, "gpu": gpu, "alimentation": alim}
                        ):
                            continue
                        base = {
                            "cpu": cpu,
                            "carte_mere": carte,
                            "ram": ram,
                            "gpu": gpu,
                            "alimentation": alim,
                            "stockage": stockage,
                        }
                        if prix_total(base) > budget:
                            continue
                        config = completer(catalogue, base, budget)
                        if config is not None:
                            configs.append(config)
    return configs


def filtrer_catalogue(catalogue, contraintes):
    """Copie du catalogue sans les composants qui ne respectent pas les contraintes.

    contraintes est un dict qui peut contenir :
      - marque_gpu : "Nvidia" ou "AMD" (fabricant de la puce graphique)
      - marque_cpu : "Intel" ou "AMD"
      - ram_min_go : quantité de RAM minimum, en Go
    Une contrainte absente ou à None ne retire rien. Le catalogue d'origine
    n'est pas modifié.
    """
    contraintes = contraintes or {}
    filtre = dict(catalogue)
    if contraintes.get("marque_gpu"):
        filtre["gpu"] = [g for g in catalogue["gpu"] if g["fabricant"] == contraintes["marque_gpu"]]
    if contraintes.get("marque_cpu"):
        filtre["cpu"] = [c for c in catalogue["cpu"] if c["marque"] == contraintes["marque_cpu"]]
    if contraintes.get("ram_min_go"):
        filtre["ram"] = [r for r in catalogue["ram"] if r["capacite_go"] >= contraintes["ram_min_go"]]
    return filtre


def budget_minimum(catalogue, gpu_integree=False):
    """Prix de la config valide la moins chère du catalogue (None s'il n'y en a aucune).

    On demande à generer_configs toutes les configs valides, sans limite de
    budget (budget infini), puis on garde le plus petit prix total.
    gpu_integree=True compte aussi les PC sans carte graphique (bureautique).
    """
    configs = generer_configs(catalogue, float("inf"), gpu_integree)
    if not configs:
        return None
    return min(prix_total(config) for config in configs)


def score(config, profil, budget):
    p = PROFILS[profil]
    ram_score = min(config["ram"]["capacite_go"], 64) / 64 * 100
    prix_score = 100 - 100 * prix_total(config) / budget
    return (
        p["cpu"] * config["cpu"]["perf_score"]
        + p["gpu"] * config["gpu"]["perf_score"]
        + p["ram"] * ram_score
        + p["prix"] * prix_score
    )


def meilleures_configs(catalogue, budget, profil, nombre=5, gpu_integree=None):
    """Les meilleures configs pour l'usage, variées (plateformes, processeur + carte).

    gpu_integree : None = selon l'usage (oui pour la bureautique).
    """
    if gpu_integree is None:
        gpu_integree = gpu_integree_permise(profil)
    configs = generer_configs(catalogue, budget, gpu_integree)
    configs.sort(key=lambda c: score(c, profil, budget), reverse=True)
    choisies = []
    plateformes_vues = set()
    paires_vues = set()

    for config in configs:
        carte = config["carte_mere"]
        plateforme = (carte["socket"], carte["type_ram"])
        paire = (config["cpu"]["id"], config["gpu"]["id"])
        if plateforme in plateformes_vues or paire in paires_vues:
            continue
        plateformes_vues.add(plateforme)
        paires_vues.add(paire)
        choisies.append(config)
        if len(choisies) == nombre:
            return choisies

    for config in configs:
        if len(choisies) >= nombre:
            break
        paire = (config["cpu"]["id"], config["gpu"]["id"])
        if paire in paires_vues:
            continue
        paires_vues.add(paire)
        choisies.append(config)
    return choisies


if __name__ == "__main__":
    from catalogue import charger_catalogue

    catalogue = charger_catalogue()
    for config in meilleures_configs(catalogue, 1200, "gaming", nombre=3):
        print(f"--- {prix_total(config)} € (score {score(config, 'gaming', 1200):.1f})")
        for cat, c in config.items():
            print(f"  {cat:16} {c['marque']} {c['modele']} ({c['prix_eur']} €)")