"""Réglage commun des tests (lu automatiquement par pytest).

Le module ia calcule son catalogue et ses budgets minimums dès son import. On
l'importe donc ici une première fois avec le catalogue d'exemple et sans aucune
offre : les tests ne dépendent ni de data/*.csv ni de data/offres.csv.

Sans offre, le mode « prix vérifiés uniquement » ne laisserait aucun composant : on le
coupe ici. Ses propres tests (test_offres.py) le réactivent.
"""
import os

os.environ["LUCKYWARE_PRIX_VERIFIES"] = "non"

import catalogue
from catalogue_exemple import CATALOGUE_EXEMPLE

_vraies_fonctions = catalogue.charger_catalogue, catalogue.charger_offres
catalogue.charger_catalogue = lambda: CATALOGUE_EXEMPLE
catalogue.charger_offres = lambda *args, **kwargs: {}
try:
    import ia  # noqa: F401
finally:
    catalogue.charger_catalogue, catalogue.charger_offres = _vraies_fonctions
