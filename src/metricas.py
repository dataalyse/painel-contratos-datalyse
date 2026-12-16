"""Medidas do painel: uma função por medida DAX (docs/05_POWER_BI.md).

Cada função recebe as tabelas já filtradas (fMedicoes, fCustos ou dContratos),
como o contexto de filtro faz no Power BI. Não depende do Streamlit.
`dividir` imita DIVIDE: devolve NaN (em branco) quando o denominador é zero.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

ALIQ_DEDUCOES_PADRAO = 0.0865


def dividir(numerador: float, denominador: float) -> float:
    if denominador is None or denominador == 0 or pd.isna(denominador):
        return math.nan
    return float(numerador) / float(denominador)


def _soma(df: pd.DataFrame, coluna: str) -> float:
    return float(round(df[coluna].sum(), 2)) if len(df) else 0.0


# --- fMedicoes -------------------------------------------------------------
def receita_bruta(med: pd.DataFrame) -> float:
    """Receita Bruta = SUM(fMedicoes[Valor_Faturado])"""
    return _soma(med, "Valor_Faturado")


def valor_medido(med: pd.DataFrame) -> float:
    """Valor Medido = SUM(fMedicoes[Valor_Medido])"""
    return _soma(med, "Valor_Medido")


def glosas(med: pd.DataFrame) -> float:
    """Glosas = SUM(fMedicoes[Valor_Glosa])"""
    return _soma(med, "Valor_Glosa")


def perc_glosa(med: pd.DataFrame) -> float:
    """% Glosa = DIVIDE([Glosas], [Valor Medido])"""
    return dividir(glosas(med), valor_medido(med))


def retencoes(med: pd.DataFrame) -> float:
    """Retenções = SUM(fMedicoes[Total_Retencoes])"""
    return _soma(med, "Total_Retencoes")


def liquido_a_receber(med: pd.DataFrame) -> float:
    """Líquido a Receber = SUM(fMedicoes[Valor_Liquido_a_Receber])"""
    return _soma(med, "Valor_Liquido_a_Receber")


def recebido(med: pd.DataFrame) -> float:
    """Recebido = SUM(fMedicoes[Valor_Recebido])"""
    return _soma(med, "Valor_Recebido")


def a_receber(med: pd.DataFrame) -> float:
    """A Receber = SUM(fMedicoes[Saldo_a_Receber])"""
    return _soma(med, "Saldo_a_Receber")


def atrasado(med: pd.DataFrame) -> float:
    """Atrasado = CALCULATE([A Receber], fMedicoes[Status_Recebimento] = "Atrasado")"""
    return a_receber(med[med["Status_Recebimento"] == "Atrasado"])


def aguardando_atesto(med: pd.DataFrame) -> float:
    """Aguardando Atesto = CALCULATE([A Receber], fMedicoes[Status_Recebimento] = "Aguardando atesto")
    (líquido, a mesma base da coluna "Aguardando atesto" do aging)"""
    return a_receber(med[med["Status_Recebimento"] == "Aguardando atesto"])


def perc_recebido(med: pd.DataFrame) -> float:
    """% Recebido = DIVIDE([Recebido], [Líquido a Receber])"""
    return dividir(recebido(med), liquido_a_receber(med))


def prazo_medio_receb(med: pd.DataFrame) -> float:
    """Prazo Médio Receb. = AVERAGE(fMedicoes[Dias_Emissao_ao_Recebimento])"""
    dias = med["Dias_Emissao_ao_Recebimento"].dropna() if len(med) else pd.Series(dtype=float)
    return float(dias.astype(float).mean()) if len(dias) else math.nan


# --- DRE (fMedicoes + fCustos) ---------------------------------------------
def deducoes(med: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Deduções = [Receita Bruta] * MAX(Premissas[AliqDeducoes])"""
    return receita_bruta(med) * aliq_deducoes


def receita_liquida(med: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Receita Líquida = [Receita Bruta] - [Deduções]"""
    return receita_bruta(med) - deducoes(med, aliq_deducoes)


def custos_diretos(cus: pd.DataFrame) -> float:
    """Custos Diretos = SUM(fCustos[Total_Custos_Diretos])"""
    return _soma(cus, "Total_Custos_Diretos")


def lucro_bruto(med: pd.DataFrame, cus: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Lucro Bruto = [Receita Líquida] - [Custos Diretos]"""
    return receita_liquida(med, aliq_deducoes) - custos_diretos(cus)


def margem_bruta(med: pd.DataFrame, cus: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Margem Bruta % = DIVIDE([Lucro Bruto], [Receita Bruta])"""
    return dividir(lucro_bruto(med, cus, aliq_deducoes), receita_bruta(med))


def despesas_admin(cus: pd.DataFrame) -> float:
    """Despesas Admin = SUM(fCustos[Despesas_Admin_Rateadas])"""
    return _soma(cus, "Despesas_Admin_Rateadas")


def resultado_operacional(med: pd.DataFrame, cus: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Resultado Operacional = [Lucro Bruto] - [Despesas Admin]"""
    return lucro_bruto(med, cus, aliq_deducoes) - despesas_admin(cus)


def margem_operacional(med: pd.DataFrame, cus: pd.DataFrame, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> float:
    """Margem Operacional % = DIVIDE([Resultado Operacional], [Receita Bruta])"""
    return dividir(resultado_operacional(med, cus, aliq_deducoes), receita_bruta(med))


# --- dContratos ------------------------------------------------------------
def saldo_contratual(con: pd.DataFrame) -> float:
    """Saldo Contratual = SUM(dContratos[Saldo_Contratual])"""
    return _soma(con, "Saldo_Contratual")


def vencem_em_90_dias(con: pd.DataFrame) -> int:
    """Vencem em 90 dias = CALCULATE(COUNTROWS(dContratos), dContratos[Status_Contrato] = "Vence em até 90 dias")"""
    return int((con["Status_Contrato"] == "Vence em até 90 dias").sum()) if len(con) else 0


def perc_executado_ponderado(con: pd.DataFrame) -> float:
    """% Executado (ponderado) = DIVIDE(SUM(Faturado_Ate_2025) + SUM(Faturado_2026), SUM(Valor_Global_Atualizado))"""
    if not len(con):
        return math.nan
    return dividir(con["Faturado_Ate_2025"].sum() + con["Faturado_2026"].sum(), con["Valor_Global_Atualizado"].sum())


# --- Agrupamentos (equivalem a pôr uma dimensão no eixo do visual) ----------
def dre_por(med: pd.DataFrame, cus: pd.DataFrame, chave: str, aliq_deducoes: float = ALIQ_DEDUCOES_PADRAO) -> pd.DataFrame:
    """DRE com uma linha por valor de `chave` (ex.: ID_Contrato ou Competencia).

    A chave precisa existir em fMedicoes e em fCustos.
    """
    rec = med.groupby(chave)["Valor_Faturado"].sum().rename("Receita_Bruta")
    cd = cus.groupby(chave)["Total_Custos_Diretos"].sum().rename("Custos_Diretos")
    da = cus.groupby(chave)["Despesas_Admin_Rateadas"].sum().rename("Despesas_Admin")
    dre = pd.concat([rec, cd, da], axis=1).fillna(0.0)
    dre["Deducoes"] = dre["Receita_Bruta"] * aliq_deducoes
    dre["Receita_Liquida"] = dre["Receita_Bruta"] - dre["Deducoes"]
    dre["Lucro_Bruto"] = dre["Receita_Liquida"] - dre["Custos_Diretos"]
    dre["Resultado_Operacional"] = dre["Lucro_Bruto"] - dre["Despesas_Admin"]
    rb = dre["Receita_Bruta"].replace(0, np.nan)
    dre["Margem_Bruta"] = dre["Lucro_Bruto"] / rb
    dre["Margem_Operacional"] = dre["Resultado_Operacional"] / rb
    colunas = ["Receita_Bruta", "Deducoes", "Receita_Liquida", "Custos_Diretos", "Lucro_Bruto",
               "Despesas_Admin", "Resultado_Operacional", "Margem_Bruta", "Margem_Operacional"]
    return dre[colunas].reset_index()
