import json

import ollama

from catalogue import charger_catalogue
from generateur import meilleures_configs
from regles import prix_total

MODELE = "qwen3.5:9b"
CATALOGUE = charger_catalogue()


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


def choisir_et_expliquer(budget, profil, precisions, candidates):
    options = "\n\n".join(
        decrire_config(i, c) for i, c in enumerate(candidates, start=1)
    )
    prompt = (
        "Tu es un conseiller expert en PC.\n"
        f"Un utilisateur a un budget de {budget} euros pour un usage de type "
        f"'{profil}'. Ses précisions : {precisions or 'aucune'}.\n\n"
        "Voici des configurations déjà vérifiées (compatibles et dans le budget) :\n\n"
        f"{options}\n\n"
        "Choisis celle qui lui convient le mieux. Dans 'choix', donne son "
        "numéro. Dans 'explication', explique-lui en français, en 4 à 6 "
        "phrases, pourquoi cette configuration lui convient. Appuie-toi "
        "uniquement sur les composants et caractéristiques listés, sans rien "
        "inventer, et ne mentionne pas les numéros de configuration."
    )
    schema = {
        "type": "object",
        "properties": {
            "choix": {"type": "integer"},
            "explication": {"type": "string"},
        },
        "required": ["choix", "explication"],
    }
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        options={"num_ctx": 8192},
    )
    resultat = json.loads(reponse["message"]["content"])
    numero = resultat["choix"]
    if not 1 <= numero <= len(candidates):
        numero = 1
    return candidates[numero - 1], resultat["explication"]


def proposer(budget, profil, precisions=""):
    candidates = meilleures_configs(CATALOGUE, budget, profil, nombre=4)
    if not candidates:
        return None, "Aucune configuration possible avec ce budget."
    return choisir_et_expliquer(budget, profil, precisions, candidates)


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