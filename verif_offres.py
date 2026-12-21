r"""Vérifie data/offres.csv. À lancer après chaque modification du fichier :

    .venv\Scripts\python.exe verif_offres.py
"""
import sys

from catalogue import (FICHIER_OFFRES, charger_catalogue, est_un_exemple,
                       lire_lignes_offres, verifier_offres)

lignes = lire_lignes_offres()
exemples = sum(1 for ligne in lignes if est_un_exemple(ligne))
print(f"{FICHIER_OFFRES.name} : {len(lignes) - exemples} offre(s), "
      f"{exemples} ligne(s) d'exemple ignorée(s).")

problemes = verifier_offres(lignes, charger_catalogue())
if problemes:
    print(f"\n{len(problemes)} problème(s) à corriger :")
    for probleme in problemes:
        print("  -", probleme)
    sys.exit(1)
print("Tout est bon !")
