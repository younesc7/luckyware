import json
import re
from functools import lru_cache

import ollama

from catalogue import charger_catalogue
from generateur import (
    meilleures_configs, budget_minimum, filtrer_catalogue, gpu_integree_permise,
)
from regles import prix_total, est_gpu_integree, consommation_estimee

MODELE = "qwen3.5:9b"
CATALOGUE = charger_catalogue()
# Calculé une seule fois au démarrage, à partir du catalogue (None si aucun PC possible)
BUDGET_MINIMUM = budget_minimum(CATALOGUE)  # PC avec carte graphique (tous les usages)
# PC sans carte graphique (bureautique) : c'est le minimum le plus bas du catalogue
BUDGET_MINIMUM_SANS_CARTE = budget_minimum(CATALOGUE, gpu_integree=True)

# Pour les messages : « Pour du gaming, il faut au moins… »
USAGES = {
    "gaming": "du gaming",
    "creation": "de la création / du montage",
    "bureautique": "de la bureautique",
    "polyvalent": "un usage polyvalent",
}
# Pour les consignes de l'IA : ce que veut dire chaque usage
DESCRIPTIONS_USAGE = {
    "gaming": "gaming (jeux vidéo)",
    "creation": "création (montage vidéo, photo, 3D)",
    "bureautique": "bureautique (internet, mails, documents, vidéos)",
    "polyvalent": "polyvalent (un peu de jeu, un peu de montage et de la bureautique)",
}


def decrire_composant(c):
    if est_gpu_integree(c):
        return "aucune carte graphique : puce graphique intégrée au processeur (0 €)"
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
        f"'{DESCRIPTIONS_USAGE.get(profil, profil)}'. "
        f"Ses précisions : {precisions or 'aucune'}.\n\n"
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


USAGES_EXIGEANTS = ("gaming", "creation", "polyvalent")


def points_attention(config, profil=None):
    """Points « À savoir » calculés par le code (pas par l'IA)."""
    points = []
    if est_gpu_integree(config["gpu"]):
        points.append(
            "Pas de carte graphique : la puce intégrée au processeur suffit pour la "
            "bureautique et les vidéos, mais pas pour les jeux récents."
        )
    if profil in USAGES_EXIGEANTS and config["cpu"]["coeurs"] <= 4:
        points.append(
            "Processeur d'entrée de gamme : suffisant pour débuter, limitant dans "
            "les jeux et le montage récents."
        )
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


# ---------------------------------------------------------------------------
# Résumé « En bref » : écrit par le code, à partir du catalogue uniquement
# ---------------------------------------------------------------------------
TYPES_STOCKAGE = {"NVMe": "SSD NVMe", "SATA": "SSD SATA", "HDD": "disque dur"}
MARGE_CONFORTABLE = 1.5  # puissance >= 1,5 x la consommation estimée


def taille_stockage(capacite_go):
    """1000 -> « 1 To », 2000 -> « 2 To », 500 -> « 500 Go »"""
    if capacite_go >= 1000 and capacite_go % 1000 == 0:
        return f"{capacite_go // 1000} To"
    return f"{capacite_go} Go"


def resumer_config(config, budget):
    """Résumé point par point : [(libellé, texte), …]. Aucun chiffre ne vient de l'IA."""
    cpu, gpu, ram = config["cpu"], config["gpu"], config["ram"]
    alim, stockage = config["alimentation"], config["stockage"]
    points = [("Processeur", f"{cpu['modele']}, {cpu['coeurs']} cœurs / {cpu['threads']} threads")]

    if est_gpu_integree(gpu):
        points.append(("Carte graphique", "intégrée au processeur (pas de carte séparée)"))
    else:
        points.append(("Carte graphique", f"{gpu['chipset']}, {gpu['vram_go']} Go de mémoire vidéo"))

    par_barrette = ram["capacite_go"] // ram["nb_barrettes"]
    points.append(("Mémoire", f"{ram['capacite_go']} Go {ram['type_ram']} "
                              f"({ram['nb_barrettes']} × {par_barrette} Go)"))

    conso = consommation_estimee(config)
    marge = ("marge confortable" if alim["puissance_w"] >= MARGE_CONFORTABLE * conso
             else "marge suffisante")
    points.append(("Alimentation", f"{alim['puissance_w']} W, {alim['certification']}, pour une "
                                   f"consommation estimée à {conso} W ({marge})"))

    type_stockage = TYPES_STOCKAGE.get(stockage["type"], stockage["type"])
    points.append(("Stockage", f"{type_stockage} {taille_stockage(stockage['capacite_go'])}"))

    total = prix_total(config)
    reste = budget - total
    fin = f"il te reste {reste} €" if reste > 0 else "budget utilisé en entier"
    points.append(("Budget", f"{total} € sur {budget} €, {fin}"))
    return points


# ---------------------------------------------------------------------------
# Raisons du choix : calculées par le code, à partir des données uniquement
# ---------------------------------------------------------------------------
def marge_alimentation(config):
    """(consommation estimée en W, « marge confortable » ou « marge suffisante »)"""
    conso = consommation_estimee(config)
    puissance = config["alimentation"]["puissance_w"]
    marge = "marge confortable" if puissance >= MARGE_CONFORTABLE * conso else "marge suffisante"
    return conso, marge


# Pourquoi la carte graphique compte, selon l'usage
ROLE_CARTE_GRAPHIQUE = {
    "gaming": "en jeu, c'est la pièce qui compte le plus",
    "creation": "elle accélère le montage et les rendus",
    "polyvalent": "elle sert au jeu comme au montage",
    "bureautique": "elle gère l'affichage sans effort",
}
ROLE_PROCESSEUR = {
    "gaming": "pour accompagner la carte graphique en jeu",
    "creation": "utiles pour le montage",
    "polyvalent": "utiles pour le montage comme pour le jeu",
    "bureautique": "largement assez pour la bureautique",
}


def jugement_memoire(capacite_go, profil):
    if profil == "creation":
        return "le niveau conseillé pour le montage" if capacite_go >= 32 \
            else "suffisant pour débuter le montage"
    if profil == "bureautique":
        return "largement assez pour la bureautique"
    return "confortable pour jouer et garder des applis ouvertes" if capacite_go >= 32 \
        else "suffisant pour jouer aujourd'hui"


def raisons_du_choix(config, budget, profil, contraintes=None):
    """Raisons du choix, rangées par catégorie : [(catégorie, phrase), …].

    Tout vient des données (catalogue, règles, budget) : c'est la seule
    matière que l'IA a le droit de reformuler.
    """
    cpu, gpu, ram, alim = config["cpu"], config["gpu"], config["ram"], config["alimentation"]
    total = prix_total(config)
    raisons = []

    if contraintes:
        criteres = decrire_contraintes(contraintes)
        raisons.append(("contraintes", f"{criteres[0].upper()}{criteres[1:]}, comme tu l'as demandé."))

    if est_gpu_integree(gpu):
        raisons.append(("carte graphique", "Pas de carte graphique : la puce intégrée au processeur "
                        "suffit pour la bureautique, donc un PC moins cher, plus silencieux et "
                        "plus sobre."))
    else:
        part = round(100 * gpu["prix_eur"] / total)
        role = ROLE_CARTE_GRAPHIQUE.get(profil, "elle gère l'affichage")
        raisons.append(("carte graphique", f"La {gpu['chipset']} représente {part} % du prix : "
                                           f"{role}."))

    role = ROLE_PROCESSEUR.get(profil, "pour ton usage")
    raisons.append(("processeur", f"Le {cpu['modele']} a {cpu['coeurs']} cœurs / "
                                  f"{cpu['threads']} threads, {role}."))

    raisons.append(("mémoire", f"{ram['capacite_go']} Go de RAM : "
                               f"{jugement_memoire(ram['capacite_go'], profil)}."))

    conso, marge = marge_alimentation(config)
    raisons.append(("alimentation", f"L'alimentation de {alim['puissance_w']} W couvre les "
                                    f"{conso} W estimés, avec une {marge}."))

    reste = budget - total
    if reste > 0:
        raisons.append(("budget", f"Il te reste {reste} € sur ton budget de {budget} €."))
    else:
        raisons.append(("budget", f"Ton budget de {budget} € est utilisé en entier."))
    return raisons


# Formules interdites quand des points « À savoir » sont affichés
SANS_COMPROMIS = re.compile(
    r"sans (aucun )?compromis|aucun compromis|z[ée]ro compromis|sans (aucune )?concession"
    r"|sans (aucun )?d[ée]faut|aucun d[ée]faut|sans (aucun )?probl[èe]me|aucun probl[èe]me"
    r"|sans faille|sans (aucune )?limite|aucune limite",
    re.IGNORECASE,
)
EXPLICATION_PAR_DEFAUT = (
    "C'est le meilleur compromis que j'ai trouvé pour ton budget. "
    "Jette un œil aux points « À savoir » juste en dessous."
)


def retirer_sans_compromis(texte, points):
    """Retire les phrases « sans compromis » quand la config a des points « À savoir ».

    Garde-fou du code : même si l'IA ne respecte pas la consigne, la phrase
    trompeuse n'est pas affichée. Si tout est retiré, on met une phrase simple.
    """
    if not points:
        return texte
    phrases = re.split(r"(?<=[.!?…])\s+", texte.strip())
    gardees = [phrase for phrase in phrases if not SANS_COMPROMIS.search(phrase)]
    if len(gardees) == len(phrases):
        return texte
    return " ".join(gardees) if gardees else EXPLICATION_PAR_DEFAUT


# Modèles de cartes graphiques : interdits dans l'explication d'un PC sans carte
CARTE_GRAPHIQUE_CITEE = re.compile(r"\b(?:rtx|gtx|geforce|radeon|rx\s*\d{3,4})\b", re.IGNORECASE)
EXPLICATION_SANS_CARTE = (
    "Pas de carte graphique ici : la puce intégrée au processeur suffit pour ton usage. "
    "Ton PC coûte moins cher, reste plus silencieux et consomme moins d'électricité."
)


def retirer_cartes_inventees(texte, config):
    """PC sans carte graphique : retire les phrases qui citent une carte (RTX, Radeon…).

    Garde-fou du code : l'IA ne doit pas inventer de carte graphique ni de
    performances. Si tout est retiré, on met une phrase simple.
    """
    if not est_gpu_integree(config["gpu"]):
        return texte
    phrases = re.split(r"(?<=[.!?…])\s+", texte.strip())
    gardees = [phrase for phrase in phrases if not CARTE_GRAPHIQUE_CITEE.search(phrase)]
    if len(gardees) == len(phrases):
        return texte
    return " ".join(gardees) if gardees else EXPLICATION_SANS_CARTE


# ---------------------------------------------------------------------------
# Phrase d'accroche : seule chose écrite par l'IA, contrôlée par le code
# ---------------------------------------------------------------------------
MAX_MOTS_ACCROCHE = 25

ACCROCHES_PAR_DEFAUT = {
    "gaming": "Une config équilibrée pensée pour le jeu, qui reste dans ton budget.",
    "creation": "Une config équilibrée pensée pour la création et le montage, "
                "qui reste dans ton budget.",
    "bureautique": "Une config simple et efficace pour la bureautique, qui reste dans ton budget.",
    "polyvalent": "Une config équilibrée pour un peu de tout : jeu, montage et bureautique.",
}
ACCROCHE_SANS_CARTE = ("Une config simple et économique : pas de carte graphique à payer, "
                       "donc un PC plus silencieux et plus sobre.")
ACCROCHE_GENERIQUE = "Une config équilibrée pour ton usage, qui reste dans ton budget."

# Promesses de performance interdites dans l'accroche
PROMESSE_PERFORMANCE = re.compile(
    r"\bultra\b|tou(?:s|tes) (?:les|tes) jeux|n'importe quel jeu|fluid|\bfps\b|"
    r"images? par seconde|\bà fond\b|au maximum|\bmax(?:imum|imal)?\b|réglages? (?:élevés|max)|"
    r"sans (?:aucun )?(?:lag|ralenti|latence|saccade)|aucun (?:lag|ralentissement)|"
    r"haute résolution|plus (?:gourmands|exigeants)|ray[ -]?tracing|surpuissant|"
    r"puissance brute|performances? (?:élevées|exceptionnelles|maximales|de pointe|extrêmes)|"
    r"très rapide|ultra[- ]rapide|\b[48]k\b",
    re.IGNORECASE,
)
# Lucky tutoie : une accroche qui vouvoie est refusée
VOUVOIEMENT = re.compile(r"\b(?:vous|votre|vos)\b", re.IGNORECASE)
# Familles de composants : interdites aussi (version stricte : aucun composant cité)
FAMILLES_COMPOSANTS = ("rtx", "gtx", "geforce", "radeon", "rx", "ryzen", "core i3", "core i5",
                       "core i7", "core i9", "core ultra", "threadripper", "arc", "ddr4", "ddr5",
                       "nvme", "sata")


def _noms_interdits():
    """Marques, fabricants et modèles du catalogue : l'accroche ne doit en citer aucun."""
    noms = set(FAMILLES_COMPOSANTS)
    for composants in CATALOGUE.values():
        for c in composants:
            noms.add(str(c["marque"]).lower())
            noms.add(str(c["modele"]).lower())
            if c.get("fabricant"):
                noms.add(str(c["fabricant"]).lower())
    noms.discard("")
    return noms


NOMS_INTERDITS = _noms_interdits()


def cite_un_composant(phrase):
    t = phrase.lower()
    return any(re.search(rf"(?<!\w){re.escape(nom)}(?!\w)", t) for nom in NOMS_INTERDITS)


def accroche_par_defaut(profil, config):
    if est_gpu_integree(config["gpu"]):
        return ACCROCHE_SANS_CARTE
    return ACCROCHES_PAR_DEFAUT.get(profil, ACCROCHE_GENERIQUE)


def verifier_accroche(texte, config, profil, points):
    """Garde-fou (version stricte) : renvoie la phrase de l'IA, ou la phrase par défaut.

    Refusée si : vide, plus de 25 mots, un chiffre, un composant / une marque,
    une promesse de performance, du vouvoiement, « sans compromis » (avec des points À savoir),
    ou une carte graphique alors qu'il n'y en a pas. Seule la première phrase compte.
    """
    defaut = accroche_par_defaut(profil, config)
    phrases = re.split(r"(?<=[.!?…])\s+", (texte or "").strip().strip("\"«» "))
    phrase = phrases[0].strip() if phrases else ""
    if not phrase:
        return defaut
    if retirer_sans_compromis(phrase, points) != phrase:
        return defaut
    if retirer_cartes_inventees(phrase, config) != phrase:
        return defaut
    if len(phrase.split()) > MAX_MOTS_ACCROCHE:
        return defaut
    if re.search(r"\d", phrase):
        return defaut
    if cite_un_composant(phrase) or PROMESSE_PERFORMANCE.search(phrase):
        return defaut
    if VOUVOIEMENT.search(phrase):
        return defaut
    return phrase


def rediger_accroche(budget, profil, precisions, config):
    """L'IA écrit UNE phrase d'accroche ; le code la vérifie (verifier_accroche)."""
    points = points_attention(config, profil)
    lignes = "\n".join(f"- {cat} : {decrire_composant(c)}" for cat, c in config.items())
    prompt = (
        f"Un utilisateur cherche un PC pour un usage de type "
        f"'{DESCRIPTIONS_USAGE.get(profil, profil)}'. "
        f"Ses précisions : {precisions or 'aucune'}.\n"
        f"Voici la configuration retenue (pour toi seulement) :\n{lignes}\n\n"
        "Écris UNE seule phrase d'accroche en français, de 25 mots maximum, en le "
        "tutoyant, qui dit pourquoi cette configuration convient à son usage. "
        "Parle seulement de l'usage et de l'équilibre de la configuration. "
        "Règles strictes :\n"
        "1) ne cite aucun composant, aucune marque et aucun modèle ;\n"
        "2) n'écris aucun chiffre ni aucun nombre ;\n"
        "3) ne promets aucune performance : pas de « ultra », « tous les jeux », "
        "« fluide », « 4K », d'images par seconde ou de résolution ;\n"
        "4) tutoie-le : écris « tu », « ton », « tes », jamais « vous » ni « votre » ;\n"
        "5) réponds uniquement par la phrase, sans guillemets.\n"
        "Exemple de ton (à ne pas recopier) : « Une config bien équilibrée qui te "
        "laissera monter tes vidéos sereinement, sans dépenser plus que prévu. »"
    )
    if points:
        prompt += ("\n6) cette configuration a des limites : n'écris jamais « sans compromis », "
                   "« sans défaut » ni rien d'équivalent ; parle plutôt du meilleur compromis "
                   "pour ce budget.")
    if est_gpu_integree(config["gpu"]):
        prompt += ("\n7) il n'y a pas de carte graphique : présente-le comme un avantage "
                   "(prix plus bas, PC plus silencieux, consomme moins).")
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"num_ctx": 4096, "temperature": 0.3},
    )
    return verifier_accroche(reponse["message"]["content"], config, profil, points)


# ---------------------------------------------------------------------------
# Précisions : l'IA interprète le texte, le code vérifie et applique
# ---------------------------------------------------------------------------
VALEURS_PERMISES = {
    "marque_gpu": ("Nvidia", "AMD"),
    "marque_cpu": ("Intel", "AMD"),
}
RAM_MIN_GO, RAM_MAX_GO = 8, 128


def nettoyer_contraintes(brut):
    """Ne garde que les contraintes que le code sait appliquer.

    L'IA peut se tromper ou inventer : tout ce qui n'est pas une valeur
    attendue est ignoré. Renvoie par exemple {"marque_gpu": "Nvidia"}.
    """
    propres = {}
    if not isinstance(brut, dict):
        return propres
    for cle, permises in VALEURS_PERMISES.items():
        valeur = brut.get(cle)
        if isinstance(valeur, str):
            for permise in permises:
                if valeur.strip().lower() == permise.lower():
                    propres[cle] = permise
    ram = brut.get("ram_min_go")
    if isinstance(ram, (int, float)) and not isinstance(ram, bool):
        if RAM_MIN_GO <= ram <= RAM_MAX_GO:
            propres["ram_min_go"] = int(ram)
    return propres


def extraire_contraintes(precisions):
    """Ollama transforme le texte libre en contraintes simples (JSON au format imposé).

    L'IA ne fait qu'interpréter le texte : c'est generateur.filtrer_catalogue
    qui applique ensuite ces contraintes.
    """
    if not precisions or not precisions.strip():
        return {}
    prompt = (
        "Tu analyses les précisions d'une personne qui veut acheter un PC.\n"
        f"Ses précisions : « {precisions} »\n\n"
        "Remplis les champs suivants. Règles strictes :\n"
        "- marque_gpu : 'Nvidia' si elle veut une carte graphique Nvidia (GeForce, RTX, "
        "GTX), 'AMD' si elle veut une carte graphique AMD (Radeon, RX), sinon 'aucune'. "
        "Si elle refuse une des deux marques, choisis l'autre.\n"
        "- marque_cpu : 'Intel' si elle veut un processeur Intel (Core, i5, i7, i9), "
        "'AMD' si elle veut un processeur AMD (Ryzen), sinon 'aucune'. Si elle refuse "
        "une des deux marques, choisis l'autre.\n"
        "- ram_min_go : la quantité minimum de mémoire RAM demandée, en Go, sinon 0.\n"
        "N'invente rien : si le texte ne parle pas d'un point, réponds 'aucune' ou 0."
    )
    schema = {
        "type": "object",
        "properties": {
            "marque_gpu": {"type": "string", "enum": ["Nvidia", "AMD", "aucune"]},
            "marque_cpu": {"type": "string", "enum": ["Intel", "AMD", "aucune"]},
            "ram_min_go": {"type": "integer"},
        },
        "required": ["marque_gpu", "marque_cpu", "ram_min_go"],
    }
    reponse = ollama.chat(
        model=MODELE,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        options={"num_ctx": 2048, "temperature": 0},
    )
    try:
        brut = json.loads(reponse["message"]["content"])
    except (json.JSONDecodeError, TypeError):
        return {}
    return nettoyer_contraintes(brut)


def decrire_contraintes(contraintes):
    """{"marque_gpu": "Nvidia", "ram_min_go": 32} -> « carte graphique Nvidia, au moins 32 Go de RAM »"""
    contraintes = contraintes or {}
    morceaux = []
    if contraintes.get("marque_gpu"):
        morceaux.append(f"carte graphique {contraintes['marque_gpu']}")
    if contraintes.get("marque_cpu"):
        morceaux.append(f"processeur {contraintes['marque_cpu']}")
    if contraintes.get("ram_min_go"):
        morceaux.append(f"au moins {contraintes['ram_min_go']} Go de RAM")
    return ", ".join(morceaux)


@lru_cache(maxsize=32)
def _minimum_filtre(contraintes_triees, gpu_integree):
    return budget_minimum(filtrer_catalogue(CATALOGUE, dict(contraintes_triees)), gpu_integree)


def minimum_pour(contraintes=None, profil=None):
    """Budget minimum d'un PC complet pour cet usage et ces contraintes (None si impossible).

    Le minimum dépend de l'usage : en bureautique, un PC sans carte graphique
    est possible, donc moins cher. Sans usage précisé : PC avec carte graphique.
    """
    gpu_integree = profil is not None and gpu_integree_permise(profil, contraintes)
    if not contraintes:
        return BUDGET_MINIMUM_SANS_CARTE if gpu_integree else BUDGET_MINIMUM
    return _minimum_filtre(tuple(sorted(contraintes.items())), gpu_integree)


def message_budget_insuffisant(contraintes=None, profil=None):
    """Message quand aucune config n'entre dans le budget : donne le minimum calculé."""
    if contraintes or profil in USAGES:
        minimum = minimum_pour(contraintes, profil)
        criteres = decrire_contraintes(contraintes)
        if contraintes and minimum is None:
            return (f"Aucun PC du catalogue ne peut respecter tes critères ({criteres}). "
                    "Essaie d'en retirer un ?")
        if profil in USAGES:
            debut = f"Pour {USAGES[profil]}"
            if contraintes:
                debut += f" avec tes critères ({criteres})"
        else:
            debut = f"Avec tes critères ({criteres})"
        if minimum is None:
            return "Le catalogue ne permet de monter aucun PC complet pour le moment."
        return (
            f"{debut}, il faut au moins {minimum} € pour un PC complet. "
            "Veux-tu essayer avec ce budget ?"
        )
    if BUDGET_MINIMUM is None:
        return "Le catalogue ne permet de monter aucun PC complet pour le moment."
    return (
        f"Avec ce catalogue, il faut au moins {BUDGET_MINIMUM} € pour un PC complet. "
        "Veux-tu essayer avec ce budget ?"
    )


def proposer(budget, profil, precisions="", contraintes=None):
    """Renvoie (config, explication), ou (None, message) si rien n'est possible.

    contraintes : si on ne les donne pas, elles sont extraites des précisions.
    """
    if contraintes is None:
        contraintes = extraire_contraintes(precisions)
    catalogue = filtrer_catalogue(CATALOGUE, contraintes)
    candidates = meilleures_configs(
        catalogue, budget, profil, nombre=4,
        gpu_integree=gpu_integree_permise(profil, contraintes),
    )
    if not candidates:
        return None, message_budget_insuffisant(contraintes, profil)
    config = choisir(budget, profil, precisions, candidates)
    return config, rediger_accroche(budget, profil, precisions, config)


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