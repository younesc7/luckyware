"""Tests des offres des boutiques (data/offres.csv), sans réseau ni Ollama."""
from datetime import date

from catalogue import (charger_catalogue, charger_offres, est_un_exemple, lire_date,
                       lire_lignes_offres, lire_prix, verifier_offres)

CATALOGUE = charger_catalogue()
AUJOURD_HUI = date(2026, 12, 21)


def ligne(**changements):
    base = {"id_composant": "gpu03", "boutique": "Amazon", "prix_eur": "449.99",
            "url": "https://www.amazon.fr/dp/B0TEST0000", "date_releve": "2026-12-15", "note": ""}
    return dict(base, **changements)


def test_le_vrai_fichier_offres_est_valide():
    """Si ce test échoue, lance verif_offres.py pour voir la ligne à corriger."""
    assert verifier_offres(lire_lignes_offres(), CATALOGUE) == []


def test_ligne_correcte_acceptee():
    assert verifier_offres([ligne()], CATALOGUE, AUJOURD_HUI) == []


def test_chaque_probleme_est_detecte_avec_son_numero_de_ligne():
    lignes = [
        ligne(),                                   # ligne 2 : correcte
        ligne(id_composant="gpu99"),               # ligne 3
        ligne(prix_eur="-5"),                      # ligne 4
        ligne(prix_eur="abc"),                     # ligne 5
        ligne(url="http://www.amazon.fr/dp/X"),    # ligne 6
        ligne(date_releve="21/12/2026"),           # ligne 7
        ligne(date_releve="2026-02-30"),           # ligne 8
        ligne(date_releve="2027-01-05"),           # ligne 9 : futur
        ligne(boutique=""),                        # ligne 10
    ]
    problemes = verifier_offres(lignes, CATALOGUE, AUJOURD_HUI)
    assert [p.split(" :")[0] for p in problemes] == [f"Ligne {n}" for n in range(3, 11)]
    assert "n'existe pas dans le catalogue" in problemes[0]
    assert "invalide" in problemes[1] and "invalide" in problemes[2]
    assert "https://" in problemes[3]
    assert "AAAA-MM-JJ" in problemes[4] and "AAAA-MM-JJ" in problemes[5]
    assert "futur" in problemes[6]
    assert "boutique" in problemes[7]


def test_les_lignes_d_exemple_sont_ignorees():
    exemple = ligne(id_composant="gpu99", url="pas un lien", note="exemple")
    assert est_un_exemple(exemple)
    assert est_un_exemple(ligne(note=" Exemple "))
    assert not est_un_exemple(ligne(note="promo"))
    assert verifier_offres([exemple], CATALOGUE, AUJOURD_HUI) == []


def test_prix_arrondi_a_l_euro_au_dessus():
    assert lire_prix("449.99") == 450
    assert lire_prix("449,01") == 450
    assert lire_prix("459") == 459
    assert lire_prix("99.90 €") == 100
    assert lire_prix("0") is None
    assert lire_prix("") is None


def test_lire_date():
    assert lire_date("2026-12-21") == date(2026, 12, 21)
    assert lire_date("21/12/2026") is None
    assert lire_date("2026-13-01") is None


def test_charger_offres_garde_les_lignes_valides(tmp_path):
    fichier = tmp_path / "offres.csv"
    fichier.write_text(
        "id_composant,boutique,prix_eur,url,date_releve,note\n"
        "gpu03,Amazon,449.99,https://www.amazon.fr/dp/B0TEST0000,2026-12-15,\n"
        "gpu03,TopAchat,459,https://www.topachat.com/pages/x.html,2026-12-10,promo\n"
        "cpu14,Amazon,99.90,https://www.amazon.fr/dp/B0TEST0001,2026-12-01,exemple\n"
        "gpu99,Amazon,100,https://www.amazon.fr/dp/B0TEST0002,2026-12-01,\n",
        encoding="utf-8",
    )
    offres = charger_offres(CATALOGUE, fichier, AUJOURD_HUI)
    assert list(offres) == ["gpu03"]
    assert [(o["boutique"], o["prix_eur"]) for o in offres["gpu03"]] == [("Amazon", 450),
                                                                         ("TopAchat", 459)]
    assert offres["gpu03"][0]["date_releve"] == date(2026, 12, 15)


def test_fichier_absent_aucune_offre(tmp_path):
    assert charger_offres(CATALOGUE, tmp_path / "absent.csv") == {}
