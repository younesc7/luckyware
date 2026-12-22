import csv
from pathlib import Path

from regles import est_gpu_integree

DOSSIER_DATA = Path(__file__).parent / "data"

COLONNES_LISTES = {
    "cpu": ["type_ram"],
    "boitier": ["formats_supportes"],
    "refroidissement": ["sockets_supportes"],
}


def convertir(valeur):
    try:
        return int(valeur)
    except ValueError:
        return valeur


def charger_categorie(nom):
    chemin = DOSSIER_DATA / f"{nom}.csv"
    composants = []
    with open(chemin, encoding="utf-8", newline="") as f:
        for ligne in csv.DictReader(f):
            composant = {cle: convertir(val) for cle, val in ligne.items()}
            for colonne in COLONNES_LISTES.get(nom, []):
                composant[colonne] = ligne[colonne].split("|")
            composants.append(composant)
    return composants


def charger_catalogue():
    noms = ["cpu", "carte_mere", "ram", "gpu",
            "alimentation", "boitier", "stockage", "refroidissement"]
    return {nom: charger_categorie(nom) for nom in noms}


def trouver(catalogue, categorie, id_composant):
    for composant in catalogue[categorie]:
        if composant["id"] == id_composant:
            return composant
    raise ValueError(f"Composant introuvable : {id_composant}")

# ---------------------------------------------------------------------------
# Offres des boutiques (data/offres.csv), remplies à la main
# ---------------------------------------------------------------------------
import math
import re
from datetime import date

FICHIER_OFFRES = DOSSIER_DATA / "offres.csv"
COLONNES_OBLIGATOIRES = ["id_composant", "boutique", "prix_eur", "url", "date_releve"]
# « boutique » : vendu ET expédié par la boutique elle-même.
# « tiers » : autre vendeur hébergé par la boutique (offre ignorée par le moteur).
VENDEURS = ("boutique", "tiers")


def lire_lignes_offres(chemin=FICHIER_OFFRES):
    """Lignes brutes du fichier d'offres (liste vide si le fichier n'existe pas)."""
    chemin = Path(chemin)
    if not chemin.exists():
        return []
    # utf-8-sig : accepte aussi un fichier enregistré par le Bloc-notes
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def est_un_exemple(ligne):
    """Une ligne dont la note vaut « exemple » est ignorée par le moteur."""
    return (ligne.get("note") or "").strip().lower() == "exemple"


def lire_vendeur(ligne):
    return (ligne.get("vendeur") or "").strip().lower()


def est_un_tiers(ligne):
    """Offre d'un vendeur tiers : acceptée dans le fichier, mais ignorée par le moteur."""
    return lire_vendeur(ligne) == "tiers"


def colonnes_manquantes(chemin=FICHIER_OFFRES):
    """Colonnes attendues mais absentes de la première ligne du fichier d'offres."""
    chemin = Path(chemin)
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        presentes = csv.DictReader(f).fieldnames or []
    return [c for c in COLONNES_OBLIGATOIRES + ["vendeur"] if c not in presentes]


def lire_prix(texte):
    """« 189.99 » ou « 189,99 » -> 190 (arrondi à l'euro au-dessus). None si invalide."""
    try:
        valeur = float(str(texte).replace("€", "").replace(",", ".").strip())
    except ValueError:
        return None
    if not math.isfinite(valeur) or valeur <= 0:
        return None
    return math.ceil(valeur)


def lire_date(texte):
    """« 2026-12-21 » -> date. None si le format AAAA-MM-JJ n'est pas respecté."""
    texte = (texte or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", texte):
        return None
    try:
        return date.fromisoformat(texte)
    except ValueError:
        return None


def probleme_offre(ligne, ids_catalogue, aujourd_hui=None):
    """Premier problème trouvé sur une ligne d'offre, ou None si elle est correcte."""
    aujourd_hui = aujourd_hui or date.today()
    for colonne in COLONNES_OBLIGATOIRES:
        if not (ligne.get(colonne) or "").strip():
            return f"colonne « {colonne} » vide ou absente"
    # Colonne absente du fichier entier : signalée par colonnes_manquantes()
    if "vendeur" in ligne and lire_vendeur(ligne) not in VENDEURS:
        return (f"vendeur « {ligne['vendeur'] or ''} » invalide (écris « boutique » si l'offre est "
                "vendue et expédiée par la boutique, sinon « tiers »)")
    id_composant = ligne["id_composant"].strip()
    if id_composant not in ids_catalogue:
        return f"« {id_composant} » n'existe pas dans le catalogue"
    if lire_prix(ligne["prix_eur"]) is None:
        return f"prix « {ligne['prix_eur']} » invalide (il faut un nombre positif, ex. 189.99)"
    if not ligne["url"].strip().startswith("https://"):
        return f"le lien doit commencer par https:// (« {ligne['url']} »)"
    jour = lire_date(ligne["date_releve"])
    if jour is None:
        return f"date « {ligne['date_releve']} » invalide (format AAAA-MM-JJ, ex. 2026-12-21)"
    if jour > aujourd_hui:
        return f"date « {ligne['date_releve']} » dans le futur"
    return None


def ids_du_catalogue(catalogue):
    return {c["id"] for composants in catalogue.values() for c in composants}


def verifier_offres(lignes, catalogue, aujourd_hui=None):
    """Liste des problèmes du fichier d'offres (vide si tout est bon).

    Les lignes d'exemple sont ignorées. Les numéros de ligne sont ceux du
    fichier (la ligne 1 est celle des titres de colonnes).
    """
    ids = ids_du_catalogue(catalogue)
    problemes = []
    for numero, ligne in enumerate(lignes, start=2):
        if est_un_exemple(ligne):
            continue
        probleme = probleme_offre(ligne, ids, aujourd_hui)
        if probleme:
            problemes.append(f"Ligne {numero} : {probleme}.")
    return problemes


def charger_offres(catalogue, chemin=FICHIER_OFFRES, aujourd_hui=None):
    """Offres valides, rangées par composant : {"gpu03": [offre, …], …}.

    Les lignes d'exemple, les vendeurs tiers et les lignes avec un problème
    sont ignorés.
    """
    ids = ids_du_catalogue(catalogue)
    offres = {}
    for ligne in lire_lignes_offres(chemin):
        if est_un_exemple(ligne) or est_un_tiers(ligne) or probleme_offre(ligne, ids, aujourd_hui):
            continue
        offre = {
            "boutique": ligne["boutique"].strip(),
            "prix_eur": lire_prix(ligne["prix_eur"]),
            "url": ligne["url"].strip(),
            "date_releve": lire_date(ligne["date_releve"]),
        }
        offres.setdefault(ligne["id_composant"].strip(), []).append(offre)
    return offres


def appliquer_offres(catalogue, offres):
    """Copie du catalogue où chaque composant prend le prix de sa meilleure offre.

    Meilleure offre = la moins chère (à prix égal, la plus récente). Le composant
    garde son prix du catalogue dans « prix_catalogue » et l'offre retenue dans
    « offre ». Sans offre, rien ne change. Le catalogue d'origine n'est pas modifié.
    """
    nouveau = {}
    for categorie, composants in catalogue.items():
        liste = []
        for composant in composants:
            offres_composant = offres.get(composant["id"])
            if offres_composant:
                meilleure = min(offres_composant,
                                key=lambda o: (o["prix_eur"], -o["date_releve"].toordinal()))
                composant = dict(composant, prix_catalogue=composant["prix_eur"],
                                 prix_eur=meilleure["prix_eur"], offre=meilleure)
            liste.append(composant)
        nouveau[categorie] = liste
    return nouveau


def garder_verifies(catalogue):
    """Copie du catalogue avec seulement les composants qui ont une offre de boutique.

    À appeler après appliquer_offres(). Une catégorie peut devenir vide : le moteur
    ne trouve alors aucun PC. Le catalogue d'origine n'est pas modifié.
    """
    return {categorie: [c for c in composants if c.get("offre")]
            for categorie, composants in catalogue.items()}


def composants_sans_offre(catalogue):
    """Composants sans aucune offre, donc jamais proposés : [(catégorie, composant)]."""
    return [(categorie, c) for categorie, composants in catalogue.items()
            for c in composants if not c.get("offre")]


LIMITE_JOURS = 30  # au-delà, un prix relevé à la main peut avoir changé


def age_offre(date_releve, aujourd_hui=None):
    """Nombre de jours depuis le relevé du prix."""
    return ((aujourd_hui or date.today()) - date_releve).days


def prix_anciens(config, aujourd_hui=None, limite=LIMITE_JOURS):
    """Composants dont le prix a été relevé il y a plus de 30 jours : [(catégorie, jours)]."""
    anciens = []
    for categorie, composant in config.items():
        offre = composant.get("offre")
        if offre and age_offre(offre["date_releve"], aujourd_hui) > limite:
            anciens.append((categorie, age_offre(offre["date_releve"], aujourd_hui)))
    return anciens


def prix_non_verifies(config):
    """Catégories dont le prix vient de notre catalogue, sans aucune offre de boutique.

    La puce graphique intégrée ne s'achète pas : elle n'est jamais comptée.
    """
    return [categorie for categorie, composant in config.items()
            if not composant.get("offre") and not est_gpu_integree(composant)]


def mention_prix(config):
    """Phrase sous le total : d'où viennent les prix et quand ils ont été relevés."""
    dates = sorted({c["offre"]["date_releve"] for c in config.values() if c.get("offre")})
    if not dates:
        return "Prix du catalogue, indicatifs."
    if len(dates) == 1:
        texte = f"Prix relevés à la main le {dates[0]:%d/%m/%Y}, indicatifs"
    else:
        texte = (f"Prix relevés à la main entre le {dates[0]:%d/%m/%Y} et le "
                 f"{dates[-1]:%d/%m/%Y}, indicatifs")
    if prix_non_verifies(config):
        texte += " (prix du catalogue pour les pièces sans offre)"
    return texte + "."
