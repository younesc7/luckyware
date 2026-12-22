"""Réglage commun des tests (lu automatiquement par pytest).

Le module ia calcule son catalogue et ses budgets minimums dès son import. On
l'importe donc ici une première fois avec le catalogue d'exemple et sans aucune
offre : les tests ne dépendent ni de data/*.csv ni de data/offres.csv.
"""
import catalogue
from catalogue_exemple import CATALOGUE_EXEMPLE

_vraies_fonctions = catalogue.charger_catalogue, catalogue.charger_offres
catalogue.charger_catalogue = lambda: CATALOGUE_EXEMPLE
catalogue.charger_offres = lambda *args, **kwargs: {}
try:
    import ia  # noqa: F401
finally:
    catalogue.charger_catalogue, catalogue.charger_offres = _vraies_fonctions
