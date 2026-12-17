"""Página 4 · DRE gerencial: Quanto sobra, de fato, em cada contrato?"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src import componentes as c
from src import graficos as g
from src import metricas as m
from src.filtros import Contexto
from src.paginas._comum import card, contexto_variacao, grafico

TITULO = "DRE gerencial"
PERGUNTA = "Quanto sobra, de fato, em cada contrato?"
LIMITE_MARGEM = 0.10


def render(ctx: Contexto) -> None:
    # A DRE ignora o filtro de status de recebimento: pago ou atrasado, a receita e o custo do contrato são os mesmos
    med, cus, aliq = ctx.med_dre, ctx.cus, ctx.aliq
    rb = m.receita_bruta(med)
    lb = m.lucro_bruto(med, cus, aliq)
    res = m.resultado_operacional(med, cus, aliq)
    valores = {
        "Receita_Bruta": rb, "Deducoes": m.deducoes(med, aliq), "Receita_Liquida": m.receita_liquida(med, aliq),
        "Custos_Diretos": m.custos_diretos(cus), "Lucro_Bruto": lb, "Despesas_Admin": m.despesas_admin(cus),
        "Resultado_Operacional": res,
    }
    dre_ct = m.dre_por(med, cus, "ID_Contrato", aliq) if len(med) or len(cus) else pd.DataFrame()
    if not dre_ct.empty:
        dre_ct = dre_ct[(dre_ct["Receita_Bruta"] != 0) | (dre_ct["Custos_Diretos"] != 0)]
    baixas = dre_ct[dre_ct["Margem_Operacional"].fillna(-1) < LIMITE_MARGEM] if not dre_ct.empty else dre_ct
    mensal_rb = med.groupby("Competencia")["Valor_Faturado"].sum().reindex(ctx.meses, fill_value=0.0)

    # ③ ③ ③ ④
    k = st.columns([1.25, 1, 1, 1.1], gap="small")
    with k[0]:
        c.card_kpi("Receita bruta", c.fmt_moeda_curta(rb), contexto_variacao(mensal_rb) + f" · {ctx.periodo_txt}",
                   tipo="principal", dica=c.fmt_moeda(rb), cor_valor=c.ROXO)
    with k[1]:
        c.card_kpi("Lucro bruto", c.fmt_moeda_curta(lb),
                   f"Margem bruta <b>{c.fmt_pct(m.margem_bruta(med, cus, aliq))}</b> da receita bruta", dica=c.fmt_moeda(lb))
    with k[2]:
        mop = m.margem_operacional(med, cus, aliq)
        c.card_kpi("Resultado operacional", c.fmt_moeda_curta(res),
                   f'Margem operacional <b style="color:{c.cor_margem(mop)}">{c.fmt_pct(mop)}</b> · meta 15–25%',
                   dica=c.fmt_moeda(res))
    with k[3]:
        n = len(baixas)
        ids = " · ".join(baixas.sort_values("Margem_Operacional")["ID_Contrato"].head(4)) if n else ""
        c.card_kpi("Contratos com margem < 10%", f"{n}",
                   (f"{ids}{' …' if n > 4 else ''} · de {len(dre_ct)} com receita") if n else "Todos os contratos acima de 10%",
                   tipo="alerta", cor_alerta=c.VERMELHO if n else c.VERDE)

    # ⑤ ⑥
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("dre_cascata"):
        aviso_status = " · o filtro de status de recebimento não se aplica à DRE" if ctx.med is not ctx.med_dre else ""
        c.titulo_card("Cascata da DRE", f"Da receita bruta ao resultado operacional · {ctx.periodo_txt}{aviso_status}")
        grafico(g.cascata_dre(valores), "dre_cascata")
    with linha[1], card("dre_margem"):
        c.titulo_card("Margem operacional por mês", "Resultado ÷ receita bruta · faixa verde = meta de 15% a 25%")
        mens = m.dre_por(med, cus, "Competencia", aliq) if len(med) else pd.DataFrame()
        if not mens.empty:
            mens = mens[mens["Receita_Bruta"] > 0]
        grafico(g.margem_por_mes(mens if not mens.empty else None), "dre_margem")

    # ⑦ ⑧
    linha = st.columns([9, 3.2], gap="small")
    with linha[0], card("dre_tabela"):
        c.titulo_card("DRE por contrato", "Um contrato por linha · margem: vermelho < 10%, âmbar 10–20%, verde > 20%")
        if dre_ct.empty:
            c.sem_dados()
        else:
            tab = dre_ct.merge(ctx.con[["ID_Contrato", "Orgao_Contratante"]], on="ID_Contrato", how="left")
            tab["Contrato"] = tab["ID_Contrato"] + " – " + tab["Orgao_Contratante"].fillna("")
            tab = tab.sort_values("ID_Contrato")
            cols = [
                {"campo": "Contrato", "rotulo": "Contrato", "largura": 170},
                {"campo": "Receita_Bruta", "rotulo": "Receita bruta", "tipo": "moeda0"},
                {"campo": "Deducoes", "rotulo": "(−) Deduções", "tipo": "moeda0"},
                {"campo": "Receita_Liquida", "rotulo": "Receita líquida", "tipo": "moeda0"},
                {"campo": "Custos_Diretos", "rotulo": "(−) Custos diretos", "tipo": "moeda0"},
                {"campo": "Lucro_Bruto", "rotulo": "Lucro bruto", "tipo": "moeda0"},
                {"campo": "Despesas_Admin", "rotulo": "(−) Desp. admin", "tipo": "moeda0"},
                {"campo": "Resultado_Operacional", "rotulo": "Resultado", "tipo": "moeda0"},
                {"campo": "Margem_Operacional", "rotulo": "Margem op.", "tipo": "margem"},
            ]
            total = {k_: v for k_, v in valores.items()}
            total.update({"Contrato": "Total do grupo", "Margem_Operacional": m.dividir(res, rb)})
            c.tabela_html(tab, cols, altura_max=456, linha_total=total)
    with linha[1], card("dre_custos"):
        c.titulo_card("Composição dos custos diretos", "Participação de cada tipo de custo, por empresa")
        if cus.empty:
            c.sem_dados()
        else:
            cc = cus.merge(ctx.con[["ID_Contrato", "ID_Empresa"]], on="ID_Contrato").groupby("ID_Empresa").agg(
                Pessoal=("Custo_Pessoal", "sum"), Encargos=("Encargos_Trabalhistas", "sum"),
                Operacionais=("Custos_Operacionais", "sum"), **{"Subcontratação": ("Subcontratacao", "sum")},
            ).reset_index()
            cc["Rotulo"] = cc["ID_Empresa"]
            cc = cc.sort_values("ID_Empresa", ascending=False)
            grafico(g.composicao_custos(cc), "dre_custos")
            tot = cc[list(g.CORES_CUSTOS)].sum()
            st.markdown(
                '<div class="dl-legenda-valores">' + "".join(
                    f'<div><span class="dot" style="background:{g.CORES_CUSTOS[k_]}"></span>{k_}<br>'
                    f"<b>{c.fmt_moeda_curta(v)}</b> · {c.fmt_pct(m.dividir(v, tot.sum()))}</div>"
                    for k_, v in tot.items()) + "</div>"
                + '<p class="dl-card-sub" style="margin-top:6px">Total do grupo no período · '
                + " · ".join(f"{e} = {ctx.nome_empresa(e)}" for e in sorted(cc["ID_Empresa"])) + "</p>",
                unsafe_allow_html=True,
            )
        if not dre_ct.empty:
            # Resultado e margem por empresa (soma dos contratos de cada empresa)
            emp = dre_ct.merge(ctx.con[["ID_Contrato", "ID_Empresa"]], on="ID_Contrato", how="left")
            emp = emp.groupby("ID_Empresa", as_index=False)[["Receita_Bruta", "Resultado_Operacional"]].sum()
            emp["Margem_Operacional"] = emp["Resultado_Operacional"] / emp["Receita_Bruta"].replace(0, float("nan"))
            st.markdown('<p class="dl-card-titulo dl-subtitulo-interno">Resultado por empresa</p>', unsafe_allow_html=True)
            c.tabela_html(emp, [
                {"campo": "ID_Empresa", "rotulo": "Empresa"},
                {"campo": "Resultado_Operacional", "rotulo": "Resultado", "tipo": "moeda_curta"},
                {"campo": "Margem_Operacional", "rotulo": "Margem op.", "tipo": "margem"},
            ])
