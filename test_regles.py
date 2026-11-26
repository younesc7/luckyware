from catalogue import charger_catalogue, trouver
from regles import verifier_socket, verifier_ram, verifier_alimentation

CATALOGUE = charger_catalogue()


def comp(categorie, id_composant):
    return trouver(CATALOGUE, categorie, id_composant)


def test_socket_compatible():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm05")}
    assert verifier_socket(config) == []


def test_ryzen_am5_sur_carte_am4_refuse():
    config = {"cpu": comp("cpu", "cpu03"), "carte_mere": comp("carte_mere", "cm01")}
    assert len(verifier_socket(config)) == 1




def faire_config(cpu, carte_mere, ram):
    return {
        "cpu": comp("cpu", cpu),
        "carte_mere": comp("carte_mere", carte_mere),
        "ram": comp("ram", ram),
    }


def test_ram_compatible():
    config = faire_config("cpu03", "cm05", "ram04")
    assert verifier_ram(config) == []


def test_ram_ddr5_sur_carte_ddr4_refusee():
    config = faire_config("cpu01", "cm01", "ram04")
    assert len(verifier_ram(config)) == 1


def test_cpu_ddr4_sur_carte_ddr5_refuse():
    config = faire_config("cpu01", "cm10", "ram04")
    assert len(verifier_ram(config)) == 1


def test_intel_12400f_accepte_ddr4_et_ddr5():
    assert verifier_ram(faire_config("cpu08", "cm10", "ram04")) == []
    assert verifier_ram(faire_config("cpu08", "cm08", "ram02")) == []



def faire_config_alim(cpu, gpu, alimentation):
    return {
        "cpu": comp("cpu", cpu),
        "gpu": comp("gpu", gpu),
        "alimentation": comp("alimentation", alimentation),
    }


def test_alimentation_suffisante():
    config = faire_config_alim("cpu03", "gpu04", "psu03")
    assert verifier_alimentation(config) == []


def test_rtx_5080_sur_alim_550w_refusee():
    config = faire_config_alim("cpu07", "gpu10", "psu01")
    assert len(verifier_alimentation(config)) == 2


def test_alim_sous_la_recommandation_du_gpu():
    config = faire_config_alim("cpu03", "gpu06", "psu02")
    assert len(verifier_alimentation(config)) == 1