import json

import ollama

from catalogue import charger_catalogue, trouver
from regles import valider_config, prix_total, CATEGORIES_OBLIGATOIRES

MODELE = "qwen3.5:9b"
SEUIL_BUDGET_MIN = 0.85
CATALOGUE = charger_catalogue()

proprietes = {cat: {"type": "string"} for cat in CATEGORIES_OBLIGATOIRES}
SCHEMA = {
    "type": "object",
    "properties": proprietes,
    "required": list(proprietes),
}


def decrire_composant(c):
    details = ", ".join(
        f"{cle}={val}"
        for cle, val in c.items()
        if cle not in ("id", "marque", "modele")
    )
    return f"{c['id']} | {c['marque']} {c['modele']} | {details}"


def catalogue_en_texte():
    lignes = []
    for categorie, composants in CATALOGUE.items():
        lignes.append(f"## {categorie}")
        for c in composants:
            lignes.append("- " + decrire_composant(c))
    return "\n".join(lignes)


def construire_prompt(budget, usage):
    return (
        "Tu es un expert en configuration de PC.\n"
        f"Budget maximum : {budget} euros. Usage : {usage}.\n"
        "Choisis UN composant par catégorie, UNIQUEMENT dans le catalogue "
        "ci-dessous, en donnant son identifiant exact (exemple : cpu03). "
        "Le prix total doit rester sous le budget et les composants doivent "
        "être compatibles entre eux (socket, type de RAM, puissance, tailles). "
        "Utilise bien ton budget : vise au moins 85 % du budget, sans le dépasser, "
        "et mets l'argent dans les composants qui comptent le plus pour cet usage.\n\n"
        f"CATALOGUE :\n{catalogue_en_texte()}"
    )


def appeler_ia(messages):
    reponse = ollama.chat(
        model=MODELE,
        messages=messages,
        format=SCHEMA,
        think=False,
        options={"num_ctx": 8192},
    )
    contenu = reponse["message"]["content"]
    try:
        return json.loads(contenu)
    except json.JSONDecodeError:
        print("Réponse brute de l'IA (JSON invalide) :")
        print(contenu)
        raise


def construire_config(ids):
    return {cat: trouver(CATALOGUE, cat, ids[cat]) for cat in CATEGORIES_OBLIGATOIRES}


def resume_config(config):
    return "\n".join(
        f"- {cat} : {c['id']} {c['marque']} {c['modele']} ({c['prix_eur']} €)"
        for cat, c in config.items()
    )


def proposer_config(budget, usage, max_essais=5):
    messages = [{"role": "user", "content": construire_prompt(budget, usage)}]
    meilleure = None
    for essai in range(1, max_essais + 1):
        ids = appeler_ia(messages)
        messages.append(
            {"role": "assistant", "content": json.dumps(ids, ensure_ascii=False)}
        )
        try:
            config = construire_config(ids)
            erreurs = valider_config(config, budget)
        except ValueError as erreur:
            config = None
            erreurs = [str(erreur)]

        if config is not None and not erreurs:
            total = prix_total(config)
            if meilleure is None or total > prix_total(meilleure):
                meilleure = config
            if total >= SEUIL_BUDGET_MIN * budget:
                print(f"Essai {essai} : configuration valide.")
                return config
            erreurs = [
                f"Budget trop peu utilisé : {total} € sur {budget} €. Remplace "
                "des composants par des modèles plus performants et adaptés à "
                f"l'usage, sans dépasser {budget} €."
            ]

        print(f"Essai {essai} : à corriger ({len(erreurs)} point(s))")
        for erreur in erreurs:
            print("  -", erreur)

        detail = ""
        if config is not None:
            detail = (
                "\nVoici tes choix actuels avec leurs prix :\n"
                + resume_config(config)
                + f"\nTotal : {prix_total(config)} €.\n"
            )
        messages.append(
            {
                "role": "user",
                "content": (
                    "Ta configuration doit être corrigée :\n- "
                    + "\n- ".join(erreurs)
                    + detail
                    + "\nRenvoie une configuration complète, dans le même format."
                ),
            }
        )

    if meilleure is not None:
        print("Pas mieux trouvé : on garde la meilleure configuration valide.")
    return meilleure


def expliquer_config(config, budget, usage):
    lignes = "\n".join(
        f"- {cat} : {decrire_composant(c)}" for cat, c in config.items()
    )
    prompt = (
        f"Un utilisateur cherche un PC pour : {usage}, avec un budget de "
        f"{budget} euros.\nVoici la configuration retenue :\n{lignes}\n"
        f"Total : {prix_total(config)} €.\n\n"
        "Explique-lui en français, en 4 à 6 phrases, pourquoi cette "
        "configuration convient à son usage et à son budget. N'invente aucune "
        "caractéristique : appuie-toi uniquement sur les composants listés."
    )
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"num_ctx": 4096},
    )
    return reponse["message"]["content"]


if __name__ == "__main__":
    budget = 1200
    usage = "gaming 1440p"
    config = proposer_config(budget, usage)
    if config is None:
        print("L'IA n'a pas réussi à produire une config valide.")
    else:
        print()
        for categorie, c in config.items():
            print(f"{categorie:16} {c['marque']} {c['modele']} ({c['prix_eur']} €)")
        print("Prix total :", prix_total(config), "€")
        print()
        print(expliquer_config(config, budget, usage))