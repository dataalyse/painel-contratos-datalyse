"""Página 2 · Contratos: Como está cada contrato e quais precisam de renovação?"""
from __future__ import annotations

import streamlit as st

from src import componentes as c
from src import graficos as g
from src import metricas as m
from src.filtros import Contexto
from src.paginas._comum import card, grafico, rotulo_contrato

TITULO = "Contratos"
PERGUNTA = "Como está cada contrato e quais precisam de renovação?"


def render(ctx: Contexto) -> None:
    con = ctx.con
    ativos = con[con["Status_Contrato"] != "Encerrado"]
    vga = float(con["Valor_Global_Atualizado"].sum()) if len(con) else 0.0
    saldo = m.saldo_contratual(con)
    pexec = m.perc_executado_ponderado(con)
    n_venc = m.vencem_em_90_dias(con)
    ids_venc = list(con.loc[con["Status_Contrato"] == "Vence em até 90 dias"].sort_values("Dias_Para_Fim_Vigencia")["ID_Contrato"])

    # DRE e faturado do período: sem o filtro de status de recebimento (não muda o resultado do contrato)
    dre = m.dre_por(ctx.med_dre, ctx.cus, "ID_Contrato", ctx.aliq) if len(ctx.med_dre) else None
    base = con.copy()
    if dre is not None:
        base = base.merge(dre[["ID_Contrato", "Receita_Bruta", "Margem_Operacional"]], on="ID_Contrato", how="left")
        base["Receita_Bruta"] = base["Receita_Bruta"].fillna(0.0)
    else:
        base["Receita_Bruta"] = 0.0
        base["Margem_Operacional"] = float("nan")
    base["Rotulo"] = base.apply(rotulo_contrato, axis=1)

    # ③ ③ ③ ④
    k = st.columns([1.25, 1, 1, 1.1], gap="small")
    with k[0]:
        c.card_kpi("Contratos ativos", f"{len(ativos)}<span style='font-size:15px;color:{c.TEXTO_2};font-weight:600'> de {len(con)}</span>",
                   f"Valor global atualizado <b>{c.fmt_moeda_curta(vga)}</b>", tipo="principal", dica=c.fmt_moeda(vga))
    with k[1]:
        c.card_kpi("Saldo contratual", c.fmt_moeda_curta(saldo),
                   f"<b>{c.fmt_pct(m.dividir(saldo, vga))}</b> do valor global ainda pode ser faturado", dica=c.fmt_moeda(saldo))
    with k[2]:
        c.card_kpi("% executado médio", c.fmt_pct(pexec),
                   f"Ponderado pelo valor global · faturado até {c.fmt_data(ctx.data_base)}")
    with k[3]:
        c.card_kpi("Vencem em até 90 dias", f"{n_venc}",
                   (" · ".join(ids_venc) + " · planejar renovação") if ids_venc else "Nenhum contrato perto do fim",
                   tipo="alerta", cor_alerta=c.AMBAR if n_venc else c.VERDE)

    # ⑤ ⑥
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("ct_ranking"):
        c.titulo_card("Ranking de contratos por faturamento",
                      f"Faturado em {ctx.periodo_txt} · cor = margem operacional do contrato")
        rk = base[base["Receita_Bruta"] > 0].rename(columns={"Receita_Bruta": "Faturado"})
        grafico(g.ranking_contratos(rk), "ct_ranking")
    with linha[1], card("ct_progresso"):
        c.titulo_card("Saldo x % executado", "Quanto do valor global já foi faturado e quanto ainda resta")
        grafico(g.progresso_contratos(base), "ct_progresso")

    # ⑦ ⑧
    linha = st.columns([9, 3.2], gap="small")
    with linha[0], card("ct_tabela"):
        c.titulo_card("Tabela de contratos", "Ordenada pelo fim da vigência · faturado e margem do período filtrado"
                      " · valor global, saldo e % executado são o acumulado do contrato")
        tab = base.sort_values("Fim_Vigencia").copy()
        tab["Empresa"] = tab["ID_Empresa"]
        curto = {"Vence em até 90 dias": "Vence ≤ 90 dias"}
        tab["Status_Contrato"] = tab["Status_Contrato"].replace(curto)
        cores_status = {curto.get(k, k): v for k, v in c.CORES_STATUS_CONTRATO.items()}
        c.tabela_html(tab, [
            {"campo": "ID_Contrato", "rotulo": "Contrato"},
            {"campo": "Numero_Contrato", "rotulo": "Nº"},
            {"campo": "Orgao_Contratante", "rotulo": "Órgão", "largura": 135},
            {"campo": "Empresa", "rotulo": "Empresa"},
            {"campo": "Esfera", "rotulo": "Esfera"},
            {"campo": "Fim_Vigencia", "rotulo": "Fim vigência", "tipo": "data"},
            {"campo": "Valor_Global_Atualizado", "rotulo": "Valor global", "tipo": "moeda_curta"},
            {"campo": "Receita_Bruta", "rotulo": "Fat. período", "tipo": "moeda_curta"},
            {"campo": "Saldo_Contratual", "rotulo": "Saldo", "tipo": "moeda_curta"},
            {"campo": "Perc_Executado", "rotulo": "% executado", "tipo": "barra_pct"},
            {"campo": "Margem_Operacional", "rotulo": "Margem op.", "tipo": "margem"},
            {"campo": "Status_Contrato", "rotulo": "Status", "tipo": "status", "cores": cores_status},
        ], altura_max=430)
    with linha[1], card("ct_vencimentos"):
        c.titulo_card("Linha do tempo de vencimentos", "Próximos fins de vigência, do mais próximo ao mais distante")
        prox = con[con["Dias_Para_Fim_Vigencia"] >= 0].sort_values("Dias_Para_Fim_Vigencia").head(6)
        c.lista_atencao([{
            "cor": c.CORES_STATUS_CONTRATO[r["Status_Contrato"]],
            "titulo": f"{r['ID_Contrato']} – {r['Orgao_Contratante']}",
            "detalhe": f"Fim em {c.fmt_data(r['Fim_Vigencia'])} · {r['Gestor_Interno']}",
            "valor": f"{r['Dias_Para_Fim_Vigencia']} dias",
            "valor_sub": r["Status_Contrato"] if r["Status_Contrato"] != "Vigente" else "",
        } for _, r in prox.iterrows()], vazio="Nenhum contrato vigente para os filtros selecionados.", limite=6)
