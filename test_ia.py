import ia
from ia import proposer, message_budget_insuffisant, BUDGET_MINIMUM


# Ces tests n'appellent pas Ollama : quand le budget est trop bas,
# proposer() répond avant de demander quoi que ce soit à l'IA.


def test_budget_trop_bas_donne_le_budget_minimum():
    config, message = proposer(BUDGET_MINIMUM - 1, "gaming")
    assert config is None
    assert f"au moins {BUDGET_MINIMUM} €" in message


def test_message_budget_insuffisant_cite_le_minimum():
    assert f"{BUDGET_MINIMUM} €" in message_budget_insuffisant()


def test_message_clair_si_aucun_pc_possible(monkeypatch):
    monkeypatch.setattr(ia, "BUDGET_MINIMUM", None)
    message = message_budget_insuffisant()
    assert "None" not in message
    assert "aucun PC complet" in message
