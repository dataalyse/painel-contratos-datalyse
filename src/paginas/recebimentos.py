"""Página 3 · Recebimentos: Quem está devendo, quanto e há quanto tempo?"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from src import componentes as c
from src import graficos as g
from src import metricas as m
from src.filtros import Contexto
from src.paginas._comum import card, grafico

TITULO = "Recebimentos"
PERGUNTA = "Quem está devendo, quanto e há quanto tempo?"


def _prazo_contratual_corridos(con: pd.DataFrame) -> tuple[float, str]:
    """Prazo contratual em dias corridos (10 dias úteis ≈ 14 corridos), médio entre os contratos filtrados."""
    if con.empty:
        return 14.0, "Prazo contratual ≈ 14 dias"
    prazos = con["Prazo_Pagamento_Dias"]
    corridos = np.where(prazos == 10, 14, prazos)
    ref = float(np.mean(corridos))
    if (prazos == 10).all():
        return ref, "Prazo contratual ≈ 14 dias (10 úteis)"
    return ref, f"Prazo contratual médio ≈ {c.fmt_num(ref, 0)} dias após o atesto"


def render(ctx: Contexto) -> None:
    med = ctx.med
    aberto = med[med["Status_Recebimento"] != "Recebido"]
    arec = m.a_receber(med)
    atr_df = med[med["Status_Recebimento"] == "Atrasado"]
    atr = m.atrasado(med)
    sem_atesto = med[med["Status_Recebimento"] == "Aguardando atesto"]
    recebidas = med[med["Status_Recebimento"] == "Recebido"]
    prazo = m.prazo_medio_receb(med)

    # ③ ③ ③ ④
    k = st.columns([1.25, 1, 1, 1.1], gap="small")
    with k[0]:
        c.card_kpi("A receber", c.fmt_moeda_curta(arec),
                   f"<b>{c.fmt_pct(m.dividir(arec, m.liquido_a_receber(med)))}</b> do líquido · {len(aberto)} notas em aberto",
                   tipo="principal", dica=c.fmt_moeda(arec))
    with k[1]:
        c.card_kpi("Prazo médio de recebimento", c.fmt_dias(prazo, 1),
                   f"Da emissão da NF ao crédito · {len(recebidas)} notas recebidas")
    with k[2]:
        val = float(sem_atesto["Valor_Faturado"].sum())
        c.card_kpi("Aguardando atesto", c.fmt_moeda_curta(val),
                   f"Faturado em <b>{len(sem_atesto)} notas</b> ainda sem atesto do órgão", dica=c.fmt_moeda(val))
    with k[3]:
        maior = int(atr_df["Dias_de_Atraso"].max()) if len(atr_df) else 0
        c.card_kpi("Atrasado", c.fmt_moeda_curta(atr),
                   (f"<b>{len(atr_df)} notas</b> · maior atraso <b>{maior} dias</b>") if len(atr_df) else "Nenhuma nota vencida",
                   tipo="alerta", cor_alerta=c.VERMELHO if atr > 0 else c.VERDE, dica=c.fmt_moeda(atr))

    # ⑤ ⑥
    linha = st.columns([7, 5], gap="small")
    with linha[0], card("rc_aging"):
        c.titulo_card("Aging do valor em aberto", "Líquido a receber por faixa de atraso · quanto mais escuro, mais antigo")
        ag = aberto.groupby("Faixa_Aging").agg(Valor=("Saldo_a_Receber", "sum"), Notas=("ID_Medicao", "count")).reset_index()
        ag = ag.rename(columns={"Faixa_Aging": "Faixa"})
        grafico(g.aging(ag), "rc_aging")
    with linha[1], card("rc_prazo"):
        c.titulo_card("Prazo médio por esfera", "Dias da emissão da NF ao crédito · o prazo contratual conta a partir do atesto")
        pz = recebidas.groupby("Esfera").agg(Prazo=("Dias_Emissao_ao_Recebimento", "mean"),
                                             Notas=("ID_Medicao", "count"))
        pz = pz.reindex([e for e in ["Federal", "Estadual", "Municipal"] if e in pz.index]).reset_index()
        pz["Prazo"] = pz["Prazo"].astype(float)
        ref, rot = _prazo_contratual_corridos(ctx.con)
        grafico(g.prazo_por_esfera(pz, ref, rot), "rc_prazo")

    # ⑦ ⑧
    linha = st.columns([6.5, 5.5], gap="small")
    with linha[0], card("rc_matriz"):
        c.titulo_card("Em aberto por órgão", "Líquido a receber por órgão e faixa de aging · cor mais forte = mais dinheiro parado")
        if aberto.empty:
            c.sem_dados()
        else:
            ab = aberto.merge(ctx.con[["ID_Contrato", "Orgao_Contratante"]], on="ID_Contrato")
            mtz = ab.pivot_table(index="Orgao_Contratante", columns="Faixa_Aging", values="Saldo_a_Receber",
                                 aggfunc="sum", fill_value=0.0)
            mtz = mtz.reindex(columns=c.ORDEM_AGING, fill_value=0.0)
            mtz["Total"] = mtz.sum(axis=1)
            mtz = mtz.sort_values("Total", ascending=False).reset_index()
            maximo = float(mtz[c.ORDEM_AGING].to_numpy().max())
            cols = [{"campo": "Orgao_Contratante", "rotulo": "Órgão"}]
            cols += [{"campo": f, "rotulo": f.replace(" dias", "").replace("Aguardando atesto", "Sem atesto"),
                      "tipo": "calor", "max": maximo, "cor": c.CORES_AGING[f]} for f in c.ORDEM_AGING]
            cols += [{"campo": "Total", "rotulo": "Total", "tipo": "moeda_curta"}]
            total = {f: float(mtz[f].sum()) for f in c.ORDEM_AGING}
            total.update({"Orgao_Contratante": "Total", "Total": float(mtz["Total"].sum())})
            c.tabela_html(mtz, cols, altura_max=380, linha_total=total)
    with linha[1], card("rc_atrasadas"):
        n = len(atr_df)
        c.titulo_card("Notas atrasadas", f"{n} nota{'s' if n != 1 else ''} vencida{'s' if n != 1 else ''} · as 5 mais antigas" if n > 5
                      else "Ordenadas pelos dias de atraso")
        if atr_df.empty:
            c.lista_atencao([], vazio="Nenhuma nota atrasada para os filtros selecionados.")
        else:
            tab = atr_df.merge(ctx.con[["ID_Contrato", "Orgao_Contratante"]], on="ID_Contrato")
            tab = tab.sort_values(["Dias_de_Atraso", "Saldo_a_Receber"], ascending=[False, False])
            cols = [
                {"campo": "Numero_NF", "rotulo": "NF"},
                {"campo": "ID_Contrato", "rotulo": "Contrato"},
                {"campo": "Orgao_Contratante", "rotulo": "Órgão"},
                {"campo": "Data_Vencimento", "rotulo": "Vencimento", "tipo": "data"},
                {"campo": "Dias_de_Atraso", "rotulo": "Dias", "tipo": "dias"},
                {"campo": "Saldo_a_Receber", "rotulo": "Valor", "tipo": "moeda"},
            ]
            c.tabela_html(tab.head(5), cols)
            if n > 5:
                with st.expander(f"Ver todas as {n} notas atrasadas"):
                    c.tabela_html(tab, cols, altura_max=320)
