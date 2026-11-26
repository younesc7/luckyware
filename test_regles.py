from catalogue import charger_catalogue, trouver
from regles import verifier_socket

CATALOGUE = charger_catalogue()


def comp(categorie, id_composant):
    return trouver(CATALOGUE, categorie, id_composant)


def test_socket_compatible():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm05")}
    assert verifier_socket(config) == []


def test_ryzen_am5_sur_carte_am4_refuse():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm01")}
    assert len(verifier_socket(config)) == 1