"""Página 1 · Visão geral: Quanto faturamos, quanto entrou e quanto falta receber?"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src import componentes as c
from src import graficos as g
from src import metricas as m
from src.filtros import Contexto
from src.paginas._comum import card, contexto_variacao, grafico

TITULO = "Visão geral"
PERGUNTA = "Quanto faturamos, quanto entrou e quanto falta receber?"


def _mensal(ctx: Contexto) -> pd.DataFrame:
    idx = pd.Index(ctx.meses, name="Competencia")
    g_ = ctx.med.groupby("Competencia")
    df = pd.DataFrame({
        "Faturado": g_["Valor_Faturado"].sum(),
        "Recebido": g_["Valor_Recebido"].sum(),
        "Liquido": g_["Valor_Liquido_a_Receber"].sum(),
    }).reindex(idx, fill_value=0.0)
    df["Perc_Acum"] = df["Recebido"].cumsum() / df["Liquido"].cumsum().replace(0, float("nan"))
    return df.reset_index()


def itens_atencao(ctx: Contexto) -> list[dict]:
    """Maiores atrasos (por contrato) e contratos vencendo em até 90 dias. Até 5 itens."""
    atr = ctx.med[ctx.med["Status_Recebimento"] == "Atrasado"]
    atrasos = []
    if len(atr):
        grp = atr.groupby("ID_Contrato").agg(Valor=("Saldo_a_Receber", "sum"), Dias=("Dias_de_Atraso", "max"),
                                            Notas=("ID_Medicao", "count")).sort_values("Valor", ascending=False)
        orgaos = dict(zip(ctx.con["ID_Contrato"], ctx.con["Orgao_Contratante"]))
        for ct, r in grp.iterrows():
            atrasos.append({
                "cor": c.VERMELHO,
                "titulo": f"{orgaos.get(ct, '')} ({ct})",
                "detalhe": f"Atrasado · {int(r['Notas'])} nota{'s' if r['Notas'] > 1 else ''} · maior atraso {int(r['Dias'])} dias",
                "valor": c.fmt_moeda_curta(r["Valor"]),
                "valor_sub": f"{int(r['Dias'])} dias",
            })
    venc = ctx.con[ctx.con["Status_Contrato"] == "Vence em até 90 dias"].sort_values("Dias_Para_Fim_Vigencia")
    vencendo = [{
        "cor": c.AMBAR,
        "titulo": f"{r['ID_Contrato']} vence em {r['Dias_Para_Fim_Vigencia']} dias",
        "detalhe": f"{r['Orgao_Contratante']} · fim em {c.fmt_data(r['Fim_Vigencia'])}",
        "valor": c.fmt_moeda_curta(r["Saldo_Contratual"]),
        "valor_sub": "saldo",
    } for _, r in venc.iterrows()]

    n_atr = min(len(atrasos), max(3, 5 - len(vencendo)))
    itens = atrasos[:n_atr] + vencendo[: 5 - n_atr]
    return itens[:5]


def render(ctx: Contexto) -> None:
    med, cus = ctx.med, ctx.cus
    fat = m.receita_bruta(med)
    rec = m.recebido(med)
    atr = m.atrasado(med)
    res = m.resultado_operacional(med, cus, ctx.aliq)
    mop = m.margem_operacional(med, cus, ctx.aliq)
    notas_atr = int((med["Status_Recebimento"] == "Atrasado").sum())
    mensal = _mensal(ctx)

    # ③ ③ ③ ④ — KPIs
    k = st.columns([1.25, 1, 1, 1.1], gap="small")
    with k[0]:
        c.card_kpi("Faturado", c.fmt_moeda_curta(fat),
                   contexto_variacao(mensal.set_index("Competencia")["Faturado"]) + f" · {ctx.periodo_txt}",
                   tipo="principal", dica=c.fmt_moeda(fat), cor_valor=c.ROXO)
    with k[1]:
        c.card_kpi("Recebido", c.fmt_moeda_curta(rec),
                   f"<b>{c.fmt_pct(m.perc_recebido(med))}</b> do líquido a receber ({c.fmt_moeda_curta(m.liquido_a_receber(med))})",
                   dica=c.fmt_moeda(rec), cor_valor=c.VERDE)
    with k[2]:
        cor = c.cor_margem(mop)
        c.card_kpi("Margem operacional", f'<span style="color:{cor}">{c.fmt_pct(mop)}</span>',
                   f"Resultado de <b>{c.fmt_moeda_curta(res)}</b> · meta 15–25%")
    with k[3]:
        c.card_kpi("Atrasado", c.fmt_moeda_curta(atr),
                   f"em <b>{notas_atr} nota{'s' if notas_atr != 1 else ''}</b> · {c.fmt_pct(m.dividir(atr, m.a_receber(med)))} do que falta receber",
                   tipo="alerta", cor_alerta=c.VERMELHO if atr > 0 else c.VERDE, dica=c.fmt_moeda(atr))

    # ⑤ ⑥ — diagonal
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("vg_mensal"):
        c.titulo_card("Faturado x Recebido por mês",
                      "Por competência · a linha mostra quanto do líquido já entrou no caixa, acumulado")
        grafico(g.faturado_x_recebido_mes(mensal if len(med) else None), "vg_mensal")
    with linha[1], card("vg_destino"):
        c.titulo_card("Para onde vai o faturamento", "Cada R$ 100 medidos: o que fica no caminho e o que já entrou")
        medido = m.valor_medido(med)
        partes = {"Glosas": m.glosas(med), "Retenções": m.retencoes(med), "Recebido": rec, "A receber": m.a_receber(med)}
        fig = g.destino_faturamento(partes) if medido else None
        grafico(fig, "vg_destino")
        if fig is not None:
            itens = [("Valor medido", medido, c.NAVY), ("Faturado (medido − glosas)", fat, c.ROXO),
                     ("Glosas", partes["Glosas"], c.VERMELHO), ("Retenções na fonte", partes["Retenções"], c.NEUTRO),
                     ("Recebido", rec, c.VERDE), ("A receber", partes["A receber"], c.AMBAR)]
            st.markdown(
                '<div class="dl-legenda-valores">' + "".join(
                    f'<div><span class="dot" style="background:{cor}"></span>{nome}<br><b>{c.fmt_moeda(v)}</b></div>'
                    for nome, v, cor in itens) + "</div>",
                unsafe_allow_html=True,
            )

    # ⑦ ⑧ — base do Z
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("vg_empresa"):
        c.titulo_card("Faturamento por empresa", f"Valor faturado e participação no total · {ctx.periodo_txt}")
        emp = med.merge(ctx.con[["ID_Contrato", "ID_Empresa"]], on="ID_Contrato").groupby("ID_Empresa", as_index=False)["Valor_Faturado"].sum()
        emp = emp.rename(columns={"Valor_Faturado": "Faturado"})
        emp["Rotulo"] = [f"{e} · {ctx.nome_empresa(e)}" for e in emp["ID_Empresa"]]
        grafico(g.faturamento_por_empresa(emp), "vg_empresa")
    with linha[1], card("vg_atencao"):
        c.titulo_card("Precisa de atenção", "Maiores atrasos por contrato e contratos que vencem em até 90 dias")
        c.lista_atencao(itens_atencao(ctx))
