"""Página 5 · Glosas e retenções: Quanto dinheiro fica pelo caminho antes de entrar no caixa?"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src import componentes as c
from src import graficos as g
from src import metricas as m
from src.filtros import Contexto
from src.paginas._comum import card, grafico, rotulo_contrato

TITULO = "Glosas e retenções"
PERGUNTA = "Quanto dinheiro fica pelo caminho antes de entrar no caixa?"


def render(ctx: Contexto) -> None:
    med = ctx.med
    gl = m.glosas(med)
    ret = m.retencoes(med)
    fat = m.receita_bruta(med)
    cv = float(med["Ret_Conta_Vinculada"].sum()) if len(med) else 0.0

    por_ct = med.groupby("ID_Contrato").agg(Glosas=("Valor_Glosa", "sum"), Medido=("Valor_Medido", "sum")).reset_index()
    por_ct = por_ct.merge(ctx.con[["ID_Contrato", "Orgao_Contratante"]], on="ID_Contrato", how="left")
    por_ct["Perc_Glosa"] = por_ct["Glosas"] / por_ct["Medido"].replace(0, float("nan"))
    por_ct["Rotulo"] = por_ct.apply(rotulo_contrato, axis=1) if len(por_ct) else []

    # ③ ③ ③ ④
    k = st.columns([1.25, 1, 1, 1.1], gap="small")
    with k[0]:
        c.card_kpi("Glosas", c.fmt_moeda_curta(gl), f"<b>{c.fmt_pct(m.perc_glosa(med), 2)}</b> do valor medido ({c.fmt_moeda_curta(m.valor_medido(med))})",
                   tipo="principal", dica=c.fmt_moeda(gl), cor_valor=c.VERMELHO)
    with k[1]:
        c.card_kpi("Retenções na fonte", c.fmt_moeda_curta(ret), f"<b>{c.fmt_pct(m.dividir(ret, fat))}</b> do faturado ({c.fmt_moeda_curta(fat)})",
                   dica=c.fmt_moeda(ret))
    with k[2]:
        c.card_kpi("Conta vinculada", c.fmt_moeda_curta(cv),
                   f"Retido em conta bloqueada · <b>{c.fmt_pct(m.dividir(cv, ret))}</b> das retenções", dica=c.fmt_moeda(cv))
    with k[3]:
        top = por_ct.sort_values("Glosas", ascending=False).head(1)
        if len(top) and top["Glosas"].iloc[0] > 0:
            r = top.iloc[0]
            c.card_kpi("Contrato com maior glosa", c.fmt_moeda_curta(r["Glosas"]),
                       f"<b>{r['ID_Contrato']}</b> – {c.esc(r['Orgao_Contratante'])} · {c.fmt_pct(r['Perc_Glosa'], 2)} do medido",
                       tipo="alerta", cor_alerta=c.VERMELHO, dica=c.fmt_moeda(r["Glosas"]))
        else:
            c.card_kpi("Contrato com maior glosa", "–", "Nenhuma glosa no período", tipo="alerta", cor_alerta=c.VERDE)

    # ⑤ ⑥
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("gr_mes"):
        c.titulo_card("Glosas por mês", "Valor glosado pelos órgãos e % sobre o valor medido")
        gm = med.groupby("Competencia").agg(Glosas=("Valor_Glosa", "sum"), Medido=("Valor_Medido", "sum"))
        gm = gm.reindex(ctx.meses, fill_value=0.0)
        gm.index.name = "Competencia"
        gm["Perc_Glosa"] = gm["Glosas"] / gm["Medido"].replace(0, float("nan"))
        grafico(g.glosas_por_mes(gm.reset_index() if len(med) else None), "gr_mes")
    with linha[1], card("gr_tipo"):
        c.titulo_card("Retenções por tipo", "Valores retidos na fonte pelos órgãos, por tributo")
        tipos = pd.DataFrame({
            "Tipo": ["Tributos federais / IR", "INSS", "ISS", "Conta vinculada"],
            "Valor": [med[col].sum() if len(med) else 0.0
                      for col in ["Ret_Tributos_Federais", "Ret_INSS", "Ret_ISS", "Ret_Conta_Vinculada"]],
        })
        grafico(g.retencoes_por_tipo(tipos), "gr_tipo")

    # ⑦ ⑧
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("gr_contrato"):
        c.titulo_card("Glosas por contrato", "Só contratos com glosa · valor e % sobre o medido")
        grafico(g.glosas_por_contrato(por_ct), "gr_contrato")
    with linha[1], card("gr_esfera"):
        c.titulo_card("Retenções por esfera", "Quanto cada esfera retém do faturado")
        if med.empty:
            c.sem_dados()
        else:
            esf = med.groupby("Esfera").agg(Faturado=("Valor_Faturado", "sum"), Retido=("Total_Retencoes", "sum"))
            esf = esf.reindex([e for e in ["Federal", "Estadual", "Municipal"] if e in esf.index]).reset_index()
            esf["Perc"] = esf["Retido"] / esf["Faturado"].replace(0, float("nan"))
            c.tabela_html(esf, [
                {"campo": "Esfera", "rotulo": "Esfera", "tipo": "status", "cores": c.CORES_ESFERA},
                {"campo": "Faturado", "rotulo": "Faturado", "tipo": "moeda"},
                {"campo": "Retido", "rotulo": "Retido", "tipo": "moeda"},
                {"campo": "Perc", "rotulo": "% retido", "tipo": "pct"},
            ], linha_total={"Esfera": "Total", "Faturado": fat, "Retido": ret, "Perc": m.dividir(ret, fat)})
            st.markdown(
                f'<p class="dl-card-sub" style="margin-top:8px">Federal retém IR+CSLL+COFINS+PIS '
                f'({c.fmt_pct(ctx.premissas["RetFed_Total"], 2)}); estados e municípios retêm IR '
                f'({c.fmt_pct(ctx.premissas["RetIR_EstMun"])}); municípios também o ISS ({c.fmt_pct(ctx.premissas["RetISS"], 0)}). '
                f'INSS ({c.fmt_pct(ctx.premissas["RetINSS"], 0)}) e conta vinculada ({c.fmt_pct(ctx.premissas["RetContaVinc"], 0)}) '
                f'só com cessão de mão de obra.</p>',
                unsafe_allow_html=True,
            )
    with linha[1], card("gr_ret_mes"):
        c.titulo_card("Retenções por mês", "Total retido na fonte em cada competência")
        rm = med.groupby("Competencia")["Total_Retencoes"].sum().reindex(ctx.meses, fill_value=0.0)
        rm = rm.rename("Retido").rename_axis("Competencia").reset_index()
        grafico(g.retencoes_por_mes(rm if len(med) else None), "gr_ret_mes")
