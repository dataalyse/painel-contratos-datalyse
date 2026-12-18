"""Confere as medidas com os totais de validação de docs/02_DADOS.md (sem filtros)."""
import pandas as pd
import pytest

from src import dados, metricas as m

TOL = 0.05  # R$


@pytest.fixture(scope="module")
def modelo():
    return dados.carregar_modelo()


@pytest.fixture(scope="module")
def med(modelo):
    return modelo["fMedicoes"]


@pytest.fixture(scope="module")
def cus(modelo):
    return modelo["fCustos"]


@pytest.fixture(scope="module")
def aliq(modelo):
    return modelo["premissas"]["AliqDeducoes"]


def test_volumes(modelo):
    assert len(modelo["dEmpresas"]) == 3
    assert len(modelo["dContratos"]) == 21
    assert len(modelo["fMedicoes"]) == 228
    assert len(modelo["fCustos"]) == 228
    assert len(modelo["fAditivos"]) == 11
    assert len(modelo["dCalendario"]) == 12
    assert (modelo["fMedicoes"]["Competencia"].dt.day == 1).all()


def test_premissas(modelo):
    p = modelo["premissas"]
    assert p["DataBase"] == pd.Timestamp("2026-11-30")
    assert p["RetFed_Total"] == pytest.approx(0.0945)
    assert p["RetIR_EstMun"] == pytest.approx(0.048)
    assert p["RetINSS"] == pytest.approx(0.11)
    assert p["RetISS"] == pytest.approx(0.05)
    assert p["RetContaVinc"] == pytest.approx(0.12)
    assert p["AliqDeducoes"] == pytest.approx(0.0865)


@pytest.mark.parametrize("funcao, esperado", [
    (m.valor_medido, 40_842_614.59),
    (m.glosas, 402_791.32),
    (m.receita_bruta, 40_439_823.27),
    (m.retencoes, 7_474_040.17),
    (m.liquido_a_receber, 32_965_783.10),
    (m.recebido, 24_642_178.60),
    (m.a_receber, 8_323_604.50),
    (m.atrasado, 2_601_528.74),
])
def test_medidas_de_medicoes(med, funcao, esperado):
    assert funcao(med) == pytest.approx(esperado, abs=TOL)


def test_dre(med, cus, aliq):
    assert m.deducoes(med, aliq) == pytest.approx(3_498_044.71, abs=TOL)
    assert m.receita_liquida(med, aliq) == pytest.approx(36_941_778.56, abs=TOL)
    assert m.custos_diretos(cus) == pytest.approx(26_072_806.70, abs=TOL)
    assert m.lucro_bruto(med, cus, aliq) == pytest.approx(10_868_971.86, abs=TOL)
    assert m.despesas_admin(cus) == pytest.approx(2_661_077.34, abs=TOL)
    assert m.resultado_operacional(med, cus, aliq) == pytest.approx(8_207_894.52, abs=TOL)
    assert round(m.margem_bruta(med, cus, aliq) * 100, 1) == 26.9
    assert round(m.margem_operacional(med, cus, aliq) * 100, 1) == 20.3


def test_dre_por_contrato_soma_o_total(med, cus, aliq):
    dre = m.dre_por(med, cus, "ID_Contrato", aliq)
    assert len(dre) == 21
    assert dre["Resultado_Operacional"].sum() == pytest.approx(8_207_894.52, abs=TOL)


def test_prazo_medio(med):
    assert round(m.prazo_medio_receb(med), 1) == 58.5


def test_status_recebimento(med):
    contagem = med["Status_Recebimento"].value_counts().to_dict()
    assert contagem == {"Recebido": 167, "Aguardando atesto": 29, "Atrasado": 19, "A vencer": 13}


def test_status_contratos(modelo):
    con = modelo["dContratos"]
    assert con["Status_Contrato"].value_counts().to_dict() == {"Vigente": 18, "Vence em até 90 dias": 3}
    vencendo = sorted(con.loc[con["Status_Contrato"] == "Vence em até 90 dias", "ID_Contrato"])
    assert vencendo == ["CT09", "CT16", "CT18"]
    assert m.vencem_em_90_dias(con) == 3


def test_saldo_contratual_consistente(modelo):
    con = modelo["dContratos"]
    esperado = (con["Valor_Global_Atualizado"] - con["Faturado_Ate_2025"] - con["Faturado_2026"]).sum()
    assert m.saldo_contratual(con) == pytest.approx(esperado, abs=TOL)
    assert con["Faturado_2026"].sum() == pytest.approx(40_439_823.27, abs=TOL)


def test_vencimento_dias_uteis_roll_backward():
    """WORKDAY(sábado; 10) do Excel = 2ª feira + 9 dias úteis."""
    med = pd.DataFrame({
        "Data_Atesto_Liquidacao": pd.to_datetime(["2026-02-07", "2026-02-09", "2026-02-09", None]),
        "Prazo_Pagamento_Dias": [10, 10, 30, 10],
    })
    venc = dados._vencimento(med)
    assert venc.iloc[0] == pd.Timestamp("2026-02-20")  # sábado 07/02 → sexta 20/02
    assert venc.iloc[1] == pd.Timestamp("2026-02-23")  # segunda 09/02 → segunda 23/02
    assert venc.iloc[2] == pd.Timestamp("2026-03-11")  # 30 dias corridos
    assert pd.isna(venc.iloc[3])


def test_exportacao_csv(modelo, tmp_path):
    arquivos = dados.exportar_csv(modelo, tmp_path)
    nomes = {a.name for a in arquivos}
    assert {"dEmpresas.csv", "dContratos.csv", "fMedicoes.csv", "fCustos.csv",
            "fAditivos.csv", "dCalendario.csv"} <= nomes
    bruto = (tmp_path / "fMedicoes.csv").read_bytes()
    assert bruto.startswith(b"\xef\xbb\xbf")  # UTF-8 com BOM
    lido = pd.read_csv(tmp_path / "fMedicoes.csv", sep=";", decimal=",", encoding="utf-8-sig")
    assert len(lido) == 228
    assert lido["Valor_Faturado"].sum() == pytest.approx(40_439_823.27, abs=TOL)


def test_aging_e_contratos_negativos(med, cus, aliq):
    """Confere a nota com mais de 90 dias de atraso e os contratos com resultado negativo (docs/02_DADOS.md)."""
    aging = med.loc[med["Status_Recebimento"] == "Atrasado", "Faixa_Aging"].value_counts()
    assert aging.get("+90 dias") == 1
    assert aging.get("61–90 dias") == 1
    nota = med.set_index("ID_Medicao").loc["MD0095"]
    assert nota["Dias_de_Atraso"] == 96
    dre = m.dre_por(med, cus, "ID_Contrato", aliq).set_index("ID_Contrato")
    assert dre.loc["CT16", "Resultado_Operacional"] == pytest.approx(-179_118.31, abs=TOL)
    assert dre.loc["CT16", "Lucro_Bruto"] < 0
    assert sorted(dre.index[dre["Resultado_Operacional"] < 0]) == ["CT07", "CT16"]


def test_aguardando_atesto_igual_ao_aging(med):
    """O KPI "Aguardando atesto" e a coluna "Aguardando atesto" do aging usam a mesma base (líquido)."""
    aberto = med[med["Status_Recebimento"] != "Recebido"]
    coluna_aging = aberto.groupby("Faixa_Aging")["Saldo_a_Receber"].sum()["Aguardando atesto"]
    assert m.aguardando_atesto(med) == pytest.approx(coluna_aging, abs=TOL)
    assert m.aguardando_atesto(med) == pytest.approx(4_111_357.07, abs=TOL)
