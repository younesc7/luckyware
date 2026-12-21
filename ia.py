import json

import ollama

from catalogue import charger_catalogue
from generateur import meilleures_configs, budget_minimum
from regles import prix_total

MODELE = "qwen3.5:9b"
CATALOGUE = charger_catalogue()
# Calculé une seule fois au démarrage, à partir du catalogue (None si aucun PC possible)
BUDGET_MINIMUM = budget_minimum(CATALOGUE)


def decrire_composant(c):
    details = ", ".join(
        f"{cle}={val}"
        for cle, val in c.items()
        if cle not in ("id", "marque", "modele", "prix_eur")
    )
    return f"{c['marque']} {c['modele']} ({c['prix_eur']} €) [{details}]"


def decrire_config(numero, config):
    lignes = [f"CONFIG {numero} : total {prix_total(config)} €"]
    for categorie, c in config.items():
        lignes.append(f"  - {categorie} : {decrire_composant(c)}")
    return "\n".join(lignes)


def choisir(budget, profil, precisions, candidates):
    options = "\n\n".join(
        decrire_config(i, c) for i, c in enumerate(candidates, start=1)
    )
    prompt = (
        "Tu es un conseiller expert en PC.\n"
        f"Un utilisateur a un budget de {budget} euros pour un usage de type "
        f"'{profil}'. Ses précisions : {precisions or 'aucune'}.\n\n"
        "Voici des configurations déjà vérifiées :\n\n"
        f"{options}\n\n"
        "Réponds uniquement par le numéro de la configuration la plus adaptée."
    )
    schema = {
        "type": "object",
        "properties": {"choix": {"type": "integer"}},
        "required": ["choix"],
    }
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        options={"num_ctx": 8192, "temperature": 0.3},
    )
    numero = json.loads(reponse["message"]["content"])["choix"]
    if not 1 <= numero <= len(candidates):
        numero = 1
    return candidates[numero - 1]

PLATEFORMES_FIN_DE_VIE = ("AM4", "LGA1700")


def points_attention(config):
    points = []
    ram = config["ram"]
    carte = config["carte_mere"]
    if ram["capacite_go"] < 32:
        points.append(
            f"Seulement {ram['capacite_go']} Go de RAM : suffisant aujourd'hui, "
            "mais juste à moyen terme."
        )
    if carte["socket"] in PLATEFORMES_FIN_DE_VIE:
        points.append(
            f"Plateforme {carte['socket']} en fin de vie : peu de possibilités "
            "de mise à niveau du processeur."
        )
    if carte["type_ram"] == "DDR4":
        points.append("Mémoire DDR4 : plus ancienne que la DDR5, donc peu évolutive.")
    return points


def expliquer(budget, profil, precisions, config):
    lignes = "\n".join(
        f"- {cat} : {decrire_composant(c)}" for cat, c in config.items()
    )
    prompt = (
        f"Un utilisateur a un budget de {budget} euros pour un usage de type "
        f"'{profil}'. Ses précisions : {precisions or 'aucune'}.\n"
        f"Voici la configuration retenue (total {prix_total(config)} €) :\n"
        f"{lignes}\n\n"
        "Rédige pour lui, en français, une explication claire et utile. "
        "Règles strictes :\n"
        "1) n'énumère pas toute la liste : explique en 2 ou 3 phrases pourquoi "
        "le processeur et la carte graphique conviennent à son usage, en "
        "t'appuyant sur les caractéristiques listées entre crochets ;\n"
        "2) cite les composants avec leur nom exact et n'invente ni "
        "caractéristique ni problème ;\n"
        "3) n'écris jamais 'perf_score' ni aucun nom de champ interne : dis "
        "simplement 'très bonnes performances' ou 'performances solides' ;\n"
        "4) ne parle d'aucune autre configuration, et ne mentionne ni défaut "
        "ni limite : ils sont affichés séparément par le programme ;\n"
        "5) 80 mots maximum."
    )
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"num_ctx": 4096, "temperature": 0.3},
    )
    return reponse["message"]["content"]


def message_budget_insuffisant():
    """Message quand aucune config n'entre dans le budget : donne le minimum calculé."""
    if BUDGET_MINIMUM is None:
        return "Le catalogue ne permet de monter aucun PC complet pour le moment."
    return (
        f"Avec ce catalogue, il faut au moins {BUDGET_MINIMUM} € pour un PC complet. "
        "Veux-tu essayer avec ce budget ?"
    )


def proposer(budget, profil, precisions=""):
    candidates = meilleures_configs(CATALOGUE, budget, profil, nombre=4)
    if not candidates:
        return None, message_budget_insuffisant()
    config = choisir(budget, profil, precisions, candidates)
    return config, expliquer(budget, profil, precisions, config)


if __name__ == "__main__":
    budget = 1200
    config, explication = proposer(
        budget, "gaming", "Je joue en 1440p et je veux un PC qui tienne dans le temps."
    )
    if config is None:
        print(explication)
    else:
        for categorie, c in config.items():
            print(f"{categorie:16} {c['marque']} {c['modele']} ({c['prix_eur']} €)")
        print("Prix total :", prix_total(config), "€")
        print()
        print(explication)