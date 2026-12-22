r"""Vérifie data/offres.csv. À lancer après chaque modification du fichier :

    .venv\Scripts\python.exe verif_offres.py
"""
import sys

from catalogue import (FICHIER_OFFRES, charger_catalogue, colonnes_manquantes, est_un_exemple,
                       est_un_tiers, lire_lignes_offres, verifier_offres)

lignes = lire_lignes_offres()
exemples = sum(1 for ligne in lignes if est_un_exemple(ligne))
tiers = sum(1 for ligne in lignes if est_un_tiers(ligne) and not est_un_exemple(ligne))
print(f"{FICHIER_OFFRES.name} : {len(lignes) - exemples - tiers} offre(s) de boutique, "
      f"{tiers} offre(s) de vendeur tiers ignorée(s), "
      f"{exemples} ligne(s) d'exemple ignorée(s).")

problemes = [f"Colonne « {colonne} » absente de la première ligne."
             for colonne in colonnes_manquantes()]
problemes += verifier_offres(lignes, charger_catalogue())
if problemes:
    print(f"\n{len(problemes)} problème(s) à corriger :")
    for probleme in problemes:
        print("  -", probleme)
    sys.exit(1)
print("Tout est bon !")
