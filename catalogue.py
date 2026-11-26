import csv
from pathlib import Path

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