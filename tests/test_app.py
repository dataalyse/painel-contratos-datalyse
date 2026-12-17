"""Roda o app em modo de teste (sem navegador) com várias combinações de filtros.

Nenhuma página pode quebrar; quando não há dados, aparece a mensagem amigável.
"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"

PAGINAS = ["Visão geral", "Contratos", "Recebimentos", "DRE gerencial", "Glosas e retenções"]

CENARIOS = {
    "sem filtros": {},
    "um contrato": {"f_contrato": ["CT07"]},
    "contrato no prejuízo": {"f_contrato": ["CT16"]},
    "só Municipal": {"f_esfera": ["Municipal"]},
    "um gestor": {"f_gestor": ["Carlos Lima"]},
    "período curto": {"f_periodo": ("nov/26", "nov/26")},
    "um mês sem recebimentos + Federal": {"f_periodo": ("nov/26", "nov/26"), "f_esfera": ["Federal"]},
    "só recebidos": {"f_status": ["Recebido"]},
    "cessão Não + Estadual": {"f_cessao": ["Não"], "f_esfera": ["Estadual"]},
    "combinação vazia": {"f_contrato": ["CT01"], "f_esfera": ["Municipal"]},
    "empresa + modalidade": {"f_empresa": ["EMP03"], "f_modalidade": ["Concorrência"]},
}


def _rodar(pagina: str, filtros: dict) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["pagina"] = pagina
    for chave, valor in filtros.items():
        at.session_state[chave] = valor
    at.run()
    return at


@pytest.mark.parametrize("pagina", PAGINAS)
@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_paginas_nao_quebram(pagina, cenario):
    at = _rodar(pagina, CENARIOS[cenario])
    assert not at.exception, f"{pagina} / {cenario}: {at.exception}"


def test_combinacao_vazia_mostra_mensagem():
    at = _rodar("Visão geral", CENARIOS["combinação vazia"])
    textos = " ".join(m.value for m in at.markdown)
    assert "Nenhum contrato atende aos filtros" in textos


def test_filtros_sao_aplicados():
    textos = " ".join(m.value for m in _rodar("Contratos", CENARIOS["um contrato"]).markdown)
    assert "de 1</span>" in textos                      # 1 contrato ativo de 1
    textos = " ".join(m.value for m in _rodar("Visão geral", CENARIOS["período curto"]).markdown)
    assert "Um mês só no período" in textos
    assert "1 filtro ativo" in textos
    textos = " ".join(m.value for m in _rodar("Recebimentos", CENARIOS["só recebidos"]).markdown)
    assert "Nenhuma nota atrasada" in textos


def test_visao_geral_sem_filtros_bate_com_os_totais():
    at = _rodar("Visão geral", {})
    textos = " ".join(m.value for m in at.markdown)
    assert "R$ 40,4 mi" in textos      # Faturado 40.439.823,27
    assert "R$ 24,6 mi" in textos      # Recebido 24.642.178,60
    assert "20,3%" in textos           # Margem operacional
    assert "R$ 2,6 mi" in textos       # Atrasado 2.601.528,74
    assert "19 notas" in textos


def test_filtro_de_status_nao_muda_a_margem():
    """Status de recebimento filtra as notas, mas não a DRE: a margem continua a do período."""
    textos = " ".join(m.value for m in _rodar("Visão geral", {"f_status": ["Atrasado"]}).markdown)
    assert "20,3%" in textos
    textos = " ".join(m.value for m in _rodar("DRE gerencial", {"f_status": ["Atrasado"]}).markdown)
    assert "R$ 8,2 mi" in textos and "20,3%" in textos
    assert "não se aplica à DRE" in textos
    textos = " ".join(m.value for m in _rodar("Contratos", {"f_status": ["Atrasado"]}).markdown)
    assert "-15,0%" in textos           # margem do CT16, igual à sem filtro


def test_tabela_de_contratos_acompanha_o_periodo():
    textos = " ".join(m.value for m in _rodar("Contratos", {}).markdown)
    assert "Fat. período" in textos and "R$ 1,2 mi" in textos      # CT16 no ano: 1.194.123,01
    textos = " ".join(m.value for m in _rodar("Contratos", {"f_periodo": ("nov/26", "nov/26")}).markdown)
    assert "R$ 113 mil" in textos                                  # CT16 em nov/26: 112.632,54


def test_limpar_zera_os_filtros_de_mais_filtros():
    at = _rodar("Contratos", {"f_cessao": ["Sim"], "f_modalidade": ["Concorrência"], "f_status": ["Atrasado"]})
    versao = at.session_state["_v_extras"] if "_v_extras" in at.session_state else 0
    at.button(key="limpar_filtros").click().run()
    assert not at.exception
    for chave in ("f_cessao", "f_modalidade", "f_status"):
        assert at.session_state[chave] == []
    assert at.session_state["_v_extras"] == versao + 1   # os widgets do popover nascem de novo, vazios
    at.session_state["pagina"] = "Recebimentos"
    at.run()
    assert at.session_state["f_cessao"] == []
