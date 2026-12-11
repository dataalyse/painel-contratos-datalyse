"""Funções de apoio compartilhadas pelas páginas."""
from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from src import componentes as c
from src.graficos import CONFIG


def grafico(fig, chave: str) -> None:
    """Mostra a figura ou a mensagem amigável de 'sem dados'."""
    if fig is None:
        c.sem_dados()
    else:
        st.plotly_chart(fig, config=CONFIG, key=chave, width="stretch")


def card(chave: str, altura: int | None = None):
    """Container branco com borda (card). A key começa com 'card' para pegar o CSS."""
    return st.container(border=True, key=f"card_{chave}", height=altura or "content")


def variacao_ultimo_mes(serie_mensal: pd.Series) -> tuple[float, str]:
    """Variação do último mês vs. o anterior. Devolve (variação, texto 'nov/26 vs out/26')."""
    s = serie_mensal.dropna()
    s = s[s.index.notna()].sort_index()
    if len(s) < 2 or not s.iloc[-2]:
        return math.nan, ""
    atual, anterior = s.iloc[-1], s.iloc[-2]
    return (atual - anterior) / abs(anterior), f"{c.fmt_mes(s.index[-1])} vs {c.fmt_mes(s.index[-2])}"


def contexto_variacao(serie_mensal: pd.Series, bom_quando_sobe: bool = True) -> str:
    var, txt = variacao_ultimo_mes(serie_mensal)
    if math.isnan(var):
        return "Um mês só no período: sem comparação"
    return f"{c.seta(var, bom_quando_sobe)} {txt}"


def rotulo_contrato(row) -> str:
    orgao = str(row["Orgao_Contratante"])
    return f"{row['ID_Contrato']} – {orgao if len(orgao) <= 26 else orgao[:25] + '…'}"
