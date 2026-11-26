import csv
from pathlib import Path

for fichier in sorted(Path("data").glob("*.csv")):
    with open(fichier, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    print(f"{fichier.name} : {len(lignes)} composants")
    for ligne in lignes:
        if None in ligne or None in ligne.values():
            print("  PROBLEME sur la ligne :", ligne)