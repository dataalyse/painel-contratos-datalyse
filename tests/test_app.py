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
