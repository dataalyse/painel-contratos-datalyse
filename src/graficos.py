"""Gráficos Plotly padronizados. Cada função devolve uma figura, ou None se não houver dados.

O comentário `# Power BI:` no topo de cada função diz o visual nativo equivalente.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src import componentes as c

FONTE = "Inter, sans-serif"
GRADE = "#EFEDF8"
CONFIG = {"displayModeBar": False, "locale": "pt-BR", "responsive": True}


def _base(fig: go.Figure, altura: int = 300, legenda: bool = True, margem_esq: int = 8) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=altura,
        margin=dict(l=margem_esq, r=8, t=30 if legenda else 8, b=8),
        font=dict(family=FONTE, size=12, color=c.NAVY),
        separators=",.",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legenda,
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom",
                    font=dict(size=11, color=c.TEXTO_2), bgcolor="rgba(0,0,0,0)", traceorder="normal"),
        hoverlabel=dict(bgcolor="white", bordercolor=c.BORDA, font=dict(family=FONTE, size=12, color=c.NAVY)),
        bargap=0.28,
        barcornerradius=4,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=c.BORDA, tickfont=dict(color=c.TEXTO_2, size=11),
                     fixedrange=True)
    fig.update_yaxes(showgrid=True, gridcolor=GRADE, zeroline=False, tickfont=dict(color=c.TEXTO_2, size=11),
                     fixedrange=True)
    return fig


def _eixo_moeda_curto(valores) -> tuple[list, list]:
    """Marcas do eixo em R$ abreviado (R$ 2 mi, R$ 500 mil)."""
    maximo = max([abs(v) for v in valores] + [1])
    passos = [1, 2, 2.5, 5]
    ordem = 10 ** (len(str(int(maximo))) - 1)
    passo = next((p * ordem for p in passos if maximo / (p * ordem) <= 5), 10 * ordem)
    marcas = [i * passo for i in range(0, int(maximo // passo) + 2)]
    return marcas, [c.fmt_moeda_curta(m) if m else "0" for m in marcas]


# ---------------------------------------------------------------------------
# Visão geral
# ---------------------------------------------------------------------------
def faturado_x_recebido_mes(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de linhas e colunas agrupadas | eixo: dCalendario[Mes_Ano]
    #           | colunas: [Receita Bruta], [Recebido] | linha (eixo secundário): [% Recebido Acumulado]
    #           (medida "% Recebido Acumulado" em docs/MAPA_CONVERSAO.md: acumula desde o 1º mês filtrado)
    if df is None or df.empty:
        return None
    x = [c.fmt_mes(d) for d in df["Competencia"]]
    fig = go.Figure()
    fig.add_bar(name="Faturado", x=x, y=df["Faturado"], marker_color=c.ROXO,
                customdata=[c.fmt_moeda(v) for v in df["Faturado"]],
                hovertemplate="<b>%{x}</b><br>Faturado: %{customdata}<extra></extra>")
    fig.add_bar(name="Recebido", x=x, y=df["Recebido"], marker_color=c.VERDE,
                customdata=[c.fmt_moeda(v) for v in df["Recebido"]],
                hovertemplate="<b>%{x}</b><br>Recebido: %{customdata}<extra></extra>")
    fig.add_scatter(name="% recebido acumulado", x=x, y=df["Perc_Acum"], yaxis="y2", mode="lines+markers",
                    line=dict(color=c.NAVY, width=2), marker=dict(size=8, color=c.NAVY, line=dict(color="white", width=2)),
                    customdata=[c.fmt_pct(v) for v in df["Perc_Acum"]],
                    hovertemplate="<b>%{x}</b><br>% recebido acumulado: %{customdata}<extra></extra>")
    marcas, rotulos = _eixo_moeda_curto(list(df["Faturado"]) + list(df["Recebido"]))
    _base(fig, 270)
    fig.update_layout(
        barmode="group", bargroupgap=0.08, hovermode="x unified",
        yaxis=dict(tickvals=marcas, ticktext=rotulos, range=[0, marcas[-1] * 1.02]),
        yaxis2=dict(overlaying="y", side="right", range=[0, 1.02], tickvals=[0, 0.25, 0.5, 0.75, 1],
                    ticktext=["0%", "25%", "50%", "75%", "100%"], showgrid=False,
                    tickfont=dict(color=c.TEXTO_2, size=11), fixedrange=True),
    )
    return fig


def destino_faturamento(v: dict[str, float], altura: int = 268) -> go.Figure | None:
    # Power BI: Gráfico de cascata | categoria: tabela auxiliar "Destino" (Ordem, Etapa)
    #           | valores: SWITCH(Etapa, [Valor Medido], -[Glosas], -[Retenções], [Recebido], [A Receber])
    #           | Valor medido, Recebido e A receber marcados como "total"; Glosas e Retenções como redução
    #           (no Power BI as cores são por tipo: total / redução. Para uma cor por etapa,
    #            use colunas empilhadas com uma série invisível de base)
    medido = v.get("Medido", 0)
    if not medido:
        return None
    glosas, ret = v["Glosas"], v["Retencoes"]
    etapas = [  # (rótulo, valor exibido, base da barra, altura da barra, cor)
        ("Valor medido", medido, 0, medido, c.NAVY),
        ("(−) Glosas", -glosas, medido - glosas, glosas, c.VERMELHO),
        ("(−) Retenções<br>na fonte", -ret, medido - glosas - ret, ret, c.NEUTRO),
        ("Recebido", v["Recebido"], 0, v["Recebido"], c.VERDE),
        ("A receber", v["AReceber"], 0, v["AReceber"], c.AMBAR),
    ]
    fig = go.Figure()
    for rotulo, valor, base, alt, cor in etapas:
        # Uma série por etapa, para cada barra ter a sua cor (a cascata do Plotly só tem 3 cores)
        reducao = valor < 0
        fig.add_trace(go.Waterfall(
            x=[rotulo], y=[valor if reducao else alt], base=base + alt if reducao else 0,
            measure=["relative"], orientation="v",
            increasing=dict(marker=dict(color=cor)), decreasing=dict(marker=dict(color=cor)),
            text=[c.fmt_moeda_curta(valor).replace("-", "−")], textposition="outside", cliponaxis=False,
            textfont=dict(color=c.NAVY, size=12), constraintext="none",
            customdata=[[c.fmt_moeda(abs(valor)), c.fmt_pct(abs(valor) / medido)]],
            hovertemplate=f"<b>{rotulo.replace('<br>', ' ')}</b><br>%{{customdata[0][0]}}"
                          "<br>%{customdata[0][1]} do valor medido<extra></extra>",
            connector=dict(visible=False), showlegend=False,
        ))
    marcas, rotulos = _eixo_moeda_curto([medido])
    _base(fig, altura, legenda=False)
    fig.update_layout(waterfallmode="overlay", waterfallgap=0.3, margin=dict(l=8, r=8, t=24, b=8))
    fig.update_xaxes(tickfont=dict(size=11, color=c.TEXTO_2))
    fig.update_yaxes(tickvals=marcas, ticktext=rotulos, range=[0, medido * 1.12])
    return fig


def faturamento_por_empresa(df: pd.DataFrame, altura: int = 300) -> go.Figure | None:
    # Power BI: Gráfico de rosca | legenda: dEmpresas[Empresa] (à direita) | valores: [Receita Bruta]
    #           | cores fixas por empresa | raio interno ≈ 62% | rótulos de detalhe: "Percentual do total"
    #           | centro: cartão com [Receita Bruta] sobreposto ao meio da rosca (o visual nativo não tem texto central)
    #           (3 empresas = 3 fatias, dentro do limite de 4 fatias)
    if df is None or df.empty or not df["Faturado"].sum():
        return None
    df = df.sort_values("Faturado", ascending=False)
    total = df["Faturado"].sum()
    pcts = [v / total for v in df["Faturado"]]
    fig = go.Figure(go.Pie(
        labels=list(df["Rotulo"]), values=df["Faturado"], hole=0.62, sort=False, direction="clockwise", rotation=90,
        marker=dict(colors=[c.CORES_EMPRESA.get(e, c.ROXO) for e in df["ID_Empresa"]],
                    line=dict(color="white", width=3)),
        text=[c.fmt_pct(p) for p in pcts], textinfo="text", textposition="inside",
        insidetextorientation="horizontal", textfont=dict(family=FONTE, size=12, color="white"),
        customdata=[[r, c.fmt_moeda(v), c.fmt_pct(p)] for r, v, p in zip(df["Rotulo"], df["Faturado"], pcts)],
        hovertemplate="<b>%{customdata[0][0]}</b><br>Faturado: %{customdata[0][1]}<br>"
                      "%{customdata[0][2]} do total<extra></extra>",
    ))
    fig.add_annotation(x=0.5, y=0.53, xref="paper", yref="paper", showarrow=False, text=c.fmt_moeda_curta(total),
                       font=dict(family="Sora, sans-serif", size=24, weight=800, color=c.NAVY))
    fig.add_annotation(x=0.5, y=0.41, xref="paper", yref="paper", showarrow=False, text="faturado",
                       font=dict(family=FONTE, size=12, color=c.TEXTO_2))
    _base(fig, altura, legenda=False)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4), uniformtext=dict(minsize=10, mode="hide"))
    return fig


# ---------------------------------------------------------------------------
# Contratos
# ---------------------------------------------------------------------------
def ranking_contratos(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de barras agrupadas (ordenado por valor) | eixo: dContratos[ID_Contrato]
    #           | valores: [Receita Bruta] | cor: formatação condicional por regras em [Margem Operacional %]
    #           (<10% vermelho-rosado, 10–20% âmbar, >20% verde-azulado)
    if df is None or df.empty or not df["Faturado"].sum():
        return None
    df = df.sort_values("Faturado", ascending=True).copy()
    df["Faixa"] = df["Margem_Operacional"].map(c.faixa_margem)
    ordem = list(df["Rotulo"])
    fig = go.Figure()
    for faixa in c.FAIXAS_MARGEM:
        d = df[df["Faixa"] == faixa]
        fig.add_bar(
            name=f"Margem {faixa}", y=d["Rotulo"], x=d["Faturado"], orientation="h", marker_color=c.CORES_MARGEM[faixa],
            text=[c.fmt_moeda_curta(v) for v in d["Faturado"]], textposition="outside", cliponaxis=False,
            textfont=dict(color=c.NAVY, size=11),
            customdata=list(zip(d["Orgao_Contratante"], [c.fmt_moeda(v) for v in d["Faturado"]],
                                [c.fmt_pct(v) for v in d["Margem_Operacional"]])),
            hovertemplate="<b>%{y}</b> · %{customdata[0]}<br>Faturado: %{customdata[1]}"
                          "<br>Margem operacional: %{customdata[2]}<extra></extra>",
            showlegend=True,
        )
    _base(fig, max(200, min(330, 22 * len(df) + 40)))
    fig.update_layout(bargap=0.25)
    fig.update_yaxes(categoryorder="array", categoryarray=ordem, showgrid=False, tickfont=dict(size=10, color=c.NAVY),
                     tickmode="array", tickvals=ordem, ticktext=ordem)
    fig.update_xaxes(visible=False, range=[0, df["Faturado"].max() * 1.22])
    return fig


def progresso_contratos(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de barras 100% empilhadas | eixo: dContratos[ID_Contrato]
    #           | valores: Executado = Faturado_Ate_2025 + Faturado_2026 ; [Saldo Contratual]
    #           | % executado à direita de cada barra: rótulos de dados da série Executado, tamanho 11, negrito
    #             (ou um gráfico de barras agrupadas com [% Executado Ponderado] ao lado, alinhado pelo contrato)
    if df is None or df.empty:
        return None
    df = df.sort_values("Perc_Executado", ascending=True).copy()
    exec_ = df["Perc_Executado"].clip(0, 1)
    saldo = 1 - exec_
    fig = go.Figure()
    fig.add_bar(name="Executado", y=df["ID_Contrato"], x=exec_, orientation="h", marker_color=c.ROXO,
                marker_line=dict(color="white", width=1),
                customdata=list(zip(df["Orgao_Contratante"], [c.fmt_pct(v) for v in exec_],
                                    [c.fmt_moeda(v) for v in df["Saldo_Contratual"]])),
                hovertemplate="<b>%{y}</b> · %{customdata[0]}<br>Executado: %{customdata[1]}"
                              "<br>Saldo: %{customdata[2]}<extra></extra>")
    fig.add_bar(name="Saldo", y=df["ID_Contrato"], x=saldo, orientation="h", marker_color="#DCD7F7",
                marker_line=dict(color="white", width=1),
                customdata=list(zip(df["Orgao_Contratante"], [c.fmt_pct(v) for v in exec_],
                                    [c.fmt_moeda(v) for v in df["Saldo_Contratual"]])),
                hovertemplate="<b>%{y}</b> · %{customdata[0]}<br>Executado: %{customdata[1]}"
                              "<br>Saldo: %{customdata[2]}<extra></extra>")
    # % executado à direita da barra, fora dela: legível mesmo com barras finas
    fig.add_scatter(y=df["ID_Contrato"], x=[1.015] * len(df), mode="text", showlegend=False, hoverinfo="skip",
                    text=[f"<b>{c.fmt_pct(v, 0)}</b>" for v in exec_], textposition="middle right",
                    textfont=dict(color=c.NAVY, size=11, family=FONTE), cliponaxis=False)
    _base(fig, max(200, min(330, 22 * len(df) + 40)))
    fig.update_layout(barmode="stack", barcornerradius=0, bargap=0.18, margin=dict(l=8, r=8, t=30, b=8))
    fig.update_xaxes(range=[0, 1.12], tickvals=[0, 0.2, 0.4, 0.6, 0.8, 1], tickformat=".0%", showgrid=True, gridcolor=GRADE)
    ids = list(df["ID_Contrato"])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=10, color=c.NAVY), tickmode="array", tickvals=ids, ticktext=ids)
    return fig


# ---------------------------------------------------------------------------
# Recebimentos
# ---------------------------------------------------------------------------
def aging(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de colunas agrupadas | eixo: fMedicoes[Faixa_Aging] (ordenar por coluna de ordem)
    #           | valores: [A Receber] | cores fixas por faixa (âmbar → vermelho; atesto em cinza)
    if df is None or df.empty or not df["Valor"].sum():
        return None
    df = df.set_index("Faixa").reindex(c.ORDEM_AGING).fillna({"Valor": 0, "Notas": 0}).reset_index()
    fig = go.Figure(go.Bar(
        x=df["Faixa"], y=df["Valor"], marker_color=[c.CORES_AGING[f] for f in df["Faixa"]],
        text=[c.fmt_moeda_curta(v) if v else "" for v in df["Valor"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=c.NAVY, size=12),
        customdata=list(zip([c.fmt_moeda(v) for v in df["Valor"]], df["Notas"].astype(int))),
        hovertemplate="<b>%{x}</b><br>%{customdata[0]}<br>%{customdata[1]} nota(s)<extra></extra>",
    ))
    marcas, rotulos = _eixo_moeda_curto(df["Valor"])
    _base(fig, 270, legenda=False)
    fig.update_layout(margin=dict(l=8, r=8, t=24, b=8))
    fig.update_yaxes(tickvals=marcas, ticktext=rotulos, range=[0, df["Valor"].max() * 1.18])
    return fig


def prazo_por_esfera(df: pd.DataFrame, referencia: float, rotulo_ref: str) -> go.Figure | None:
    # Power BI: Gráfico de colunas agrupadas | eixo: dContratos[Esfera] | valores: [Prazo Médio Receb.]
    #           | linha constante no painel Análise = prazo contratual (rótulo da linha à esquerda, sem cobrir barras)
    #           | cor por regra (formatação condicional): acima do prazo contratual = âmbar, dentro = verde
    if df is None or df.empty or df["Prazo"].isna().all():
        return None
    df = df.dropna(subset=["Prazo"])
    # Prazo alto é ruim: âmbar (atenção) acima do prazo contratual, verde só se estiver dentro dele
    cores = [c.AMBAR if v > referencia else c.VERDE for v in df["Prazo"]]
    fig = go.Figure(go.Bar(
        x=df["Esfera"], y=df["Prazo"], marker_color=cores, width=0.55, showlegend=False,
        text=[c.fmt_dias(v, 1) for v in df["Prazo"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=c.NAVY, size=12),
        customdata=list(zip([c.fmt_dias(v, 1) for v in df["Prazo"]], df["Notas"].astype(int))),
        hovertemplate="<b>%{x}</b><br>Prazo médio: %{customdata[0]}<br>%{customdata[1]} notas recebidas<extra></extra>",
    ))
    fig.add_hline(y=referencia, line=dict(color=c.NAVY, width=1.5, dash="dash"))
    # O nome da linha vai na legenda, em cima do gráfico, para não ficar sobre as barras
    fig.add_scatter(x=[None], y=[None], mode="lines", name=rotulo_ref, line=dict(color=c.NAVY, width=1.5, dash="dash"))
    _base(fig, 270, legenda=True)
    fig.update_layout(margin=dict(l=8, r=8, t=30, b=8))
    fig.update_yaxes(ticksuffix=" d", range=[0, max(df["Prazo"].max(), referencia) * 1.2])
    return fig


# ---------------------------------------------------------------------------
# DRE
# ---------------------------------------------------------------------------
def cascata_dre(v: dict[str, float]) -> go.Figure | None:
    # Power BI: Gráfico de cascata | categoria: tabela auxiliar "Linhas DRE" (Ordem, Linha)
    #           | valores: SWITCH(Linha, [Receita Bruta], -[Deduções], ..., [Resultado Operacional])
    #           | cores: aumento/total = roxo, redução = rosa
    if not v.get("Receita_Bruta"):
        return None
    etapas = [
        ("Receita bruta", v["Receita_Bruta"], "absolute"),
        ("(−) Deduções", -v["Deducoes"], "relative"),
        ("Receita líquida", v["Receita_Liquida"], "total"),
        ("(−) Custos diretos", -v["Custos_Diretos"], "relative"),
        ("Lucro bruto", v["Lucro_Bruto"], "total"),
        ("(−) Despesas admin", -v["Despesas_Admin"], "relative"),
        ("Resultado", v["Resultado_Operacional"], "total"),
    ]
    rb = v["Receita_Bruta"]
    fig = go.Figure(go.Waterfall(
        x=[e[0] for e in etapas], y=[e[1] if e[2] != "total" else 0 for e in etapas],
        measure=[e[2] for e in etapas],
        text=[c.fmt_moeda_curta(e[1]) for e in etapas], textposition="outside", cliponaxis=False,
        textfont=dict(color=c.NAVY, size=12),
        customdata=[[c.fmt_moeda(e[1]), c.fmt_pct(e[1] / rb)] for e in etapas],
        hovertemplate="<b>%{x}</b><br>%{customdata[0]}<br>%{customdata[1]} da receita bruta<extra></extra>",
        increasing=dict(marker=dict(color=c.ROXO)),
        decreasing=dict(marker=dict(color=c.VERMELHO)),
        totals=dict(marker=dict(color=c.ROXO)),
        connector=dict(line=dict(color=c.BORDA, width=1)),
    ))
    # Contrato no prejuízo: lucro bruto e resultado podem ficar abaixo de zero
    minimo = min(0.0, v["Lucro_Bruto"], v["Resultado_Operacional"])
    marcas, rotulos = _eixo_moeda_curto([rb])
    if minimo < 0:
        passo = marcas[1] if len(marcas) > 1 else rb
        negativas = [-i * passo for i in range(1, int(-minimo // passo) + 2)]
        marcas = sorted(negativas) + marcas
        rotulos = [c.fmt_moeda_curta(m) if m else "0" for m in marcas]
    _base(fig, 270, legenda=False)
    fig.update_layout(margin=dict(l=8, r=8, t=24, b=8))
    fig.update_yaxes(tickvals=marcas, ticktext=rotulos, range=[minimo * 1.6 if minimo < 0 else 0, rb * 1.12],
                     zeroline=minimo < 0, zerolinecolor=c.BORDA, zerolinewidth=1)
    return fig


def margem_por_mes(df: pd.DataFrame, meta_min: float = 0.15, meta_max: float = 0.25) -> go.Figure | None:
    # Power BI: Gráfico de linhas | eixo: dCalendario[Mes_Ano] | valores: [Margem Operacional %]
    #           | linhas constantes 15% e 25% (painel Análise) com sombreamento entre elas
    if df is None or df.empty or df["Margem_Operacional"].isna().all():
        return None
    x = [c.fmt_mes(d) for d in df["Competencia"]]
    fig = go.Figure()
    fig.add_hrect(y0=meta_min, y1=meta_max, fillcolor=c.VERDE, opacity=0.10, line_width=0)
    for y in (meta_min, meta_max):
        fig.add_hline(y=y, line=dict(color=c.VERDE, width=1, dash="dot"))
    fig.add_annotation(x=0, xref="paper", y=meta_max, yref="y", text=f"Faixa-meta {c.fmt_pct(meta_min, 0)}–{c.fmt_pct(meta_max, 0)}",
                       showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=11, color="#0E7A68"))
    cores_pontos = [c.cor_margem(v) for v in df["Margem_Operacional"]]
    fig.add_scatter(x=x, y=df["Margem_Operacional"], mode="lines+markers+text", name="Margem operacional",
                    line=dict(color=c.ROXO, width=2),
                    marker=dict(size=9, color=cores_pontos, line=dict(color="white", width=2)),
                    text=[c.fmt_pct(v) for v in df["Margem_Operacional"]], textposition="top center",
                    textfont=dict(size=10, color=c.TEXTO_2),
                    customdata=list(zip([c.fmt_pct(v) for v in df["Margem_Operacional"]],
                                        [c.fmt_moeda(v) for v in df["Resultado_Operacional"]])),
                    hovertemplate="<b>%{x}</b><br>Margem operacional: %{customdata[0]}"
                                  "<br>Resultado: %{customdata[1]}<extra></extra>")
    lo = min(df["Margem_Operacional"].min(), meta_min) - 0.04
    hi = max(df["Margem_Operacional"].max(), meta_max) + 0.05
    _base(fig, 270, legenda=False)
    fig.update_layout(margin=dict(l=8, r=8, t=16, b=8))
    fig.update_yaxes(tickformat=".0%", range=[lo, hi])
    return fig


CORES_CUSTOS = {"Pessoal": c.NAVY, "Encargos": "#5F5B78", "Operacionais": c.NEUTRO, "Subcontratação": "#CFCBE3"}


def composicao_custos(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de barras 100% empilhadas | eixo: dEmpresas[ID_Empresa]
    #           | valores: SUM(Custo_Pessoal), SUM(Encargos_Trabalhistas), SUM(Custos_Operacionais), SUM(Subcontratacao)
    if df is None or df.empty or not df[list(CORES_CUSTOS)].to_numpy().sum():
        return None
    cores = CORES_CUSTOS
    total = df[list(cores)].sum(axis=1).replace(0, float("nan"))
    fig = go.Figure()
    for nome, cor in cores.items():
        pct = df[nome] / total
        fig.add_bar(
            name=nome, y=df["Rotulo"], x=pct, orientation="h", marker_color=cor, marker_line=dict(color="white", width=2),
            text=[c.fmt_pct(p, 0) if p >= 0.06 else "" for p in pct], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if nome in ("Pessoal", "Encargos") else c.NAVY, size=11),
            customdata=list(zip([c.fmt_moeda(v) for v in df[nome]], [c.fmt_pct(p) for p in pct])),
            hovertemplate=f"<b>%{{y}}</b><br>{nome}: %{{customdata[0]}} (%{{customdata[1]}})<extra></extra>",
        )
    _base(fig, max(130, 44 * len(df) + 20), legenda=False)
    fig.update_layout(barmode="stack", barcornerradius=0, bargap=0.3)
    fig.update_xaxes(visible=False, range=[0, 1])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11, color=c.NAVY))
    return fig


# ---------------------------------------------------------------------------
# Glosas e retenções
# ---------------------------------------------------------------------------
def glosas_por_mes(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de linhas e colunas agrupadas | eixo: dCalendario[Mes_Ano]
    #           | colunas: [Glosas] | linha (eixo secundário): [% Glosa]
    if df is None or df.empty or not df["Glosas"].sum():
        return None
    x = [c.fmt_mes(d) for d in df["Competencia"]]
    fig = go.Figure()
    fig.add_bar(name="Glosas", x=x, y=df["Glosas"], marker_color=c.VERMELHO,
                customdata=[c.fmt_moeda(v) for v in df["Glosas"]],
                hovertemplate="<b>%{x}</b><br>Glosas: %{customdata}<extra></extra>")
    fig.add_scatter(name="% glosa sobre o medido", x=x, y=df["Perc_Glosa"], yaxis="y2", mode="lines+markers",
                    line=dict(color=c.NAVY, width=2), marker=dict(size=8, color=c.NAVY, line=dict(color="white", width=2)),
                    customdata=[c.fmt_pct(v, 2) for v in df["Perc_Glosa"]],
                    hovertemplate="<b>%{x}</b><br>% glosa: %{customdata}<extra></extra>")
    marcas, rotulos = _eixo_moeda_curto(df["Glosas"])
    _base(fig, 270)
    top = max(df["Perc_Glosa"].max() * 1.25, 0.005)
    fig.update_layout(
        hovermode="x unified",
        yaxis=dict(tickvals=marcas, ticktext=rotulos),
        yaxis2=dict(overlaying="y", side="right", range=[0, top], tickformat=".1%", showgrid=False,
                    tickfont=dict(color=c.TEXTO_2, size=11), fixedrange=True),
    )
    return fig


def retencoes_por_tipo(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de barras agrupadas | eixo: tipo de retenção (desempilhar colunas no Power Query
    #           ou 4 medidas: SUM(Ret_Tributos_Federais), SUM(Ret_INSS), SUM(Ret_ISS), SUM(Ret_Conta_Vinculada))
    if df is None or df.empty or not df["Valor"].sum():
        return None
    df = df.sort_values("Valor")
    total = df["Valor"].sum()
    fig = go.Figure(go.Bar(
        y=df["Tipo"], x=df["Valor"], orientation="h", marker_color=c.NEUTRO,
        text=[f"{c.fmt_moeda_curta(v)} · {c.fmt_pct(v / total)}" for v in df["Valor"]],
        textposition="outside", cliponaxis=False, textfont=dict(color=c.NAVY, size=12),
        customdata=[c.fmt_moeda(v) for v in df["Valor"]],
        hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
    ))
    _base(fig, 270, legenda=False)
    fig.update_xaxes(visible=False, range=[0, df["Valor"].max() * 1.5])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=12, color=c.NAVY))
    return fig


def retencoes_por_mes(df: pd.DataFrame, altura: int = 256) -> go.Figure | None:
    # Power BI: Gráfico de colunas agrupadas | eixo: dCalendario[Mes_Ano] | valores: [Retenções]
    if df is None or df.empty or not df["Retido"].sum():
        return None
    x = [c.fmt_mes(d) for d in df["Competencia"]]
    fig = go.Figure(go.Bar(
        x=x, y=df["Retido"], marker_color=c.NEUTRO,
        customdata=[c.fmt_moeda(v) for v in df["Retido"]],
        hovertemplate="<b>%{x}</b><br>Retido: %{customdata}<extra></extra>",
    ))
    marcas, rotulos = _eixo_moeda_curto(df["Retido"])
    _base(fig, altura, legenda=False)
    fig.update_layout(yaxis=dict(tickvals=marcas, ticktext=rotulos, range=[0, marcas[-1] * 1.02]))
    fig.update_xaxes(tickangle=-45)  # cartão estreito: meses inclinados para não encavalar
    return fig


def glosas_por_contrato(df: pd.DataFrame) -> go.Figure | None:
    # Power BI: Gráfico de barras agrupadas (ordenado) | eixo: dContratos[ID_Contrato] | valores: [Glosas]
    #           | filtro do visual: [Glosas] > 0
    if df is None or df.empty or not df["Glosas"].sum():
        return None
    df = df[df["Glosas"] > 0].sort_values("Glosas")
    fig = go.Figure(go.Bar(
        y=df["Rotulo"], x=df["Glosas"], orientation="h", marker_color=c.VERMELHO,
        text=[f"{c.fmt_moeda_curta(v)} · {c.fmt_pct(p)}" for v, p in zip(df["Glosas"], df["Perc_Glosa"])],
        textposition="outside", cliponaxis=False, textfont=dict(color=c.NAVY, size=11),
        customdata=list(zip(df["Orgao_Contratante"], [c.fmt_moeda(v) for v in df["Glosas"]], [c.fmt_pct(p, 2) for p in df["Perc_Glosa"]])),
        hovertemplate="<b>%{y}</b> · %{customdata[0]}<br>Glosas: %{customdata[1]}<br>% do medido: %{customdata[2]}<extra></extra>",
    ))
    _base(fig, max(200, 24 * len(df) + 30), legenda=False)
    fig.update_xaxes(visible=False, range=[0, df["Glosas"].max() * 1.4])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11, color=c.NAVY))
    return fig
