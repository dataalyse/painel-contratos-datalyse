"""Componentes visuais: cores, formatadores pt-BR, CSS, cabeçalho, KPI, tabelas e rodapé."""
from __future__ import annotations

import base64
import html
import math
from functools import lru_cache
from pathlib import Path

import pandas as pd
import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# ---------------------------------------------------------------------------
# Cores (docs/04_VISUAL.md): a mesma coisa tem sempre a mesma cor
# ---------------------------------------------------------------------------
NAVY = "#17123D"
TEXTO_2 = "#5F5B78"
BORDA = "#E4E1F5"
FUNDO = "#F7F6FC"
BRANCO = "#FFFFFF"
ROXO = "#4F3EF7"        # faturado / receita / subtotais
ROSA_MARCA = "#D92484"  # destaques e chips
VERDE = "#14A38B"       # recebido / positivo
AMBAR = "#F2A93B"       # a vencer / atenção
VERMELHO = "#E0447C"    # atrasado / glosa / negativo
NEUTRO = "#9C98B8"      # aguardando atesto / neutro
ROXO_CLARO = "#EEEBFF"

# Sombra roxa fixa que destaca os cartões (KPI, gráficos, tabelas e barra de filtros)
SOMBRA = "0 10px 24px rgba(79, 62, 247, 0.50), 0 3px 8px rgba(79, 62, 247, 0.35)"

CORES_AGING = {
    "A vencer": "#F7DA9B",
    "1–30 dias": "#F2A93B",
    "31–60 dias": "#E8784F",
    "61–90 dias": "#E0447C",
    "+90 dias": "#A8235A",
    "Aguardando atesto": NEUTRO,
}
ORDEM_AGING = ["A vencer", "1–30 dias", "31–60 dias", "61–90 dias", "+90 dias", "Aguardando atesto"]

CORES_STATUS_RECEB = {"Recebido": VERDE, "A vencer": AMBAR, "Atrasado": VERMELHO, "Aguardando atesto": NEUTRO}
CORES_STATUS_CONTRATO = {"Vigente": VERDE, "Vence em até 90 dias": AMBAR, "Encerrado": VERMELHO}
CORES_EMPRESA = {"EMP01": "#4F3EF7", "EMP02": "#A08CFF", "EMP03": "#D92484"}
CORES_ESFERA = {"Federal": NAVY, "Estadual": "#5F5B78", "Municipal": NEUTRO}

FAIXAS_MARGEM = ["< 10%", "10–20%", "> 20%"]
CORES_MARGEM = {"< 10%": VERMELHO, "10–20%": AMBAR, "> 20%": VERDE}


def faixa_margem(m: float) -> str:
    if m is None or pd.isna(m) or m < 0.10:
        return "< 10%"
    return "10–20%" if m <= 0.20 else "> 20%"


def cor_margem(m: float) -> str:
    if m is None or pd.isna(m):
        return NEUTRO
    return CORES_MARGEM[faixa_margem(m)]


# ---------------------------------------------------------------------------
# Formatação pt-BR (sem depender do locale do sistema)
# ---------------------------------------------------------------------------
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
TRACO = "–"


def _vazio(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v)) or (not isinstance(v, str) and pd.isna(v))


def fmt_num(v, casas: int = 0) -> str:
    if _vazio(v):
        return TRACO
    v = float(v)
    s = f"{abs(v):,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if v < 0 and round(abs(v), casas) != 0 else "") + s


def fmt_moeda(v, casas: int = 2) -> str:
    """R$ 1.234.567,89"""
    if _vazio(v):
        return TRACO
    n = fmt_num(v, casas)
    return f"-R$ {n[1:]}" if n.startswith("-") else f"R$ {n}"


def fmt_moeda_curta(v) -> str:
    """R$ 40,4 mi · R$ 812 mil · R$ 950"""
    if _vazio(v):
        return TRACO
    a = abs(float(v))
    sinal = "-" if v < 0 else ""
    if a >= 1e9:
        return f"{sinal}R$ {fmt_num(a / 1e9, 1)} bi"
    if a >= 1e6:
        return f"{sinal}R$ {fmt_num(a / 1e6, 1)} mi"
    if a >= 1e3:
        return f"{sinal}R$ {fmt_num(a / 1e3, 0)} mil"
    return f"{sinal}R$ {fmt_num(a, 0)}"


def fmt_pct(v, casas: int = 1) -> str:
    """0,206 -> 20,6%"""
    if _vazio(v):
        return TRACO
    return f"{fmt_num(float(v) * 100, casas)}%"


def fmt_data(d) -> str:
    if _vazio(d):
        return TRACO
    return pd.Timestamp(d).strftime("%d/%m/%Y")


def fmt_mes(d) -> str:
    """jan/26"""
    d = pd.Timestamp(d)
    return f"{MESES[d.month - 1]}/{str(d.year)[2:]}"


def fmt_int(v) -> str:
    return fmt_num(v, 0)


def fmt_dias(v, casas: int = 0) -> str:
    if _vazio(v):
        return TRACO
    return f"{fmt_num(v, casas)} dia" + ("" if round(float(v), casas) == 1 else "s")


def esc(texto) -> str:
    return html.escape(str(texto))


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Sora:wght@600;700;800&display=swap');

html, body, [data-testid="stAppViewContainer"], .stMarkdown, button, input, textarea, select {{
  font-family: 'Inter', sans-serif;
}}
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display: none !important; }}
[data-testid="stAppViewContainer"] {{ background: {FUNDO}; }}
.block-container, [data-testid="stMainBlockContainer"] {{
  padding: 0.6rem 1.6rem 1rem 1.6rem !important; max-width: 1500px;
}}
[data-testid="stVerticalBlock"] {{ gap: 0.75rem; }}

/* Cabeçalho */
.dl-header {{
  background: linear-gradient(90deg, #120F33 0%, #24165C 100%);
  border-radius: 12px 12px 0 0; padding: 12px 22px;
  display: flex; align-items: center; gap: 28px; color: #fff;
}}
.dl-marca {{ display: flex; flex-direction: column; gap: 4px; min-width: 190px; }}
.dl-marca-logos {{ display: flex; align-items: center; gap: 10px; }}
.dl-marca-logos img.simb {{ height: 32px; }}
.dl-marca-logos img.word {{ height: 22px; }}
.dl-tagline {{ font-size: 9px; letter-spacing: 3px; color: #B9B3E6; font-weight: 500; }}
.dl-titulo {{ flex: 1; border-left: 1px solid rgba(255,255,255,.15); padding-left: 24px; }}
.dl-titulo h1 {{ font-family: 'Sora', sans-serif; font-weight: 700; font-size: 20px; margin: 0; padding: 0; color: #fff; line-height: 1.25; }}
.dl-titulo p {{ margin: 2px 0 0 0; font-size: 13px; color: #CFCAF2; }}
.dl-database {{ text-align: right; font-size: 12px; color: #CFCAF2; white-space: nowrap; }}
.dl-database b {{ display: block; font-family: 'Sora', sans-serif; font-size: 15px; color: #fff; }}
.dl-database .ativos {{ display: inline-block; margin-top: 4px; background: {ROSA_MARCA}; color: #fff; border-radius: 10px; padding: 1px 8px; font-size: 11px; font-weight: 600; }}
.dl-linha {{ height: 3px; background: linear-gradient(90deg, #4F3EF7 0%, #D92484 100%); border-radius: 0 0 3px 3px; margin-bottom: 2px; }}

/* Navegação (abas) */
.st-key-pagina {{ margin-top: 12px; }}
.st-key-pagina [data-testid="stButtonGroup"] {{ gap: 4px; }}
.st-key-pagina button {{ border-radius: 8px !important; font-weight: 600; font-size: 13px; padding: 4px 16px; }}

/* Cards: containers com key que começa com "card" */
div[class*="st-key-card"] {{
  background: {BRANCO}; border: 1px solid {BORDA} !important; border-radius: 12px !important;
  padding: 14px 16px 10px 16px !important;
  box-shadow: {SOMBRA};
}}
.st-key-dl_idioma {{ display: none !important; }}
.stMarkdown p.dl-card-titulo {{ font-weight: 600; font-size: 14px !important; color: {NAVY}; margin: 0 !important; line-height: 1.3; }}
.stMarkdown p.dl-subtitulo-interno {{ border-top: 1px solid {BORDA}; padding-top: 10px; margin-top: 6px !important; font-size: 13px !important; }}
.stMarkdown p.dl-card-sub {{ font-size: 12px !important; color: {TEXTO_2}; margin: 2px 0 2px 0 !important; line-height: 1.35; }}
div[class*="st-key-card"] [data-testid="stVerticalBlock"] {{ gap: 0.35rem; }}
/* Cartões da mesma linha com a mesma altura: o cartão estica até a altura da coluna mais alta */
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > div[class*="st-key-card"]) > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[data-testid="stLayoutWrapper"]:has(> div[class*="st-key-card"]) {{ flex: 1 1 auto; }}
/* Tabelas, legendas e notas não "vazam" do cartão: o Streamlit põe margin-bottom: -16px no markdown
   (o título do cartão mantém o ajuste, para ficar colado ao gráfico) */
div[class*="st-key-card"] [data-testid="stMarkdownContainer"]:not(:has(.dl-card-titulo)) {{ margin-bottom: 0 !important; }}

/* Barra de filtros */
.st-key-barra_filtros {{
  background: {BRANCO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 8px 14px 10px 14px; gap: 0.4rem;
  box-shadow: {SOMBRA};
}}
.st-key-barra_filtros [data-testid="stWidgetLabel"] {{ margin-bottom: 0; min-height: 1rem; }}
.st-key-f_esfera [data-testid="stButtonGroup"], .st-key-f_cessao [data-testid="stButtonGroup"] {{ flex-wrap: nowrap; gap: 4px; }}
.st-key-f_esfera button, .st-key-f_cessao button {{ padding: 2px 9px; min-height: 32px; font-size: 12px; }}
.st-key-f_esfera button[kind="pillsActive"], .st-key-f_cessao button[kind="pillsActive"] {{ background: {ROXO_CLARO}; border-color: {ROXO}; color: {NAVY}; }}
.st-key-barra_filtros [data-testid="stPopover"] button, .st-key-limpar_filtros button {{ min-height: 36px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
.st-key-linha_chips {{ border-top: 1px dashed {BORDA}; padding-top: 6px; flex-wrap: wrap; }}
.st-key-barra_filtros label p {{ font-size: 11px !important; text-transform: uppercase; letter-spacing: .6px; color: {TEXTO_2}; font-weight: 600; }}
.st-key-barra_filtros [data-baseweb="select"] > div {{ min-height: 34px; background: {FUNDO}; }}
.st-key-barra_filtros [data-baseweb="tag"] {{ background: {ROXO_CLARO} !important; color: {NAVY} !important; }}
.st-key-barra_filtros [data-baseweb="tag"] span {{ color: {NAVY} !important; }}
.dl-ativos-rotulo {{ font-size: 12px; color: {TEXTO_2}; font-weight: 600; padding-top: 6px; white-space: nowrap; }}
div[class*="st-key-chip_"] button {{
  background: {ROXO_CLARO}; border: 1px solid #D5CFFF; color: {NAVY}; border-radius: 14px;
  padding: 0 10px; min-height: 26px; font-size: 12px;
}}
div[class*="st-key-chip_"] button:hover {{ border-color: {ROSA_MARCA}; color: {ROSA_MARCA}; }}

/* KPI */
.dl-kpi {{
  background: {BRANCO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 14px 16px;
  height: 100%; min-height: 104px; box-sizing: border-box;
  box-shadow: {SOMBRA};
}}
/* O cartão de KPI ocupa a altura toda da linha (todos do mesmo tamanho) e não invade o gráfico de baixo:
   o Streamlit põe margin-bottom: -16px no bloco de markdown, o que fazia o cartão mais alto vazar. */
[data-testid="stColumn"]:has(.dl-kpi) > [data-testid="stVerticalBlock"],
[data-testid="stElementContainer"]:has(.dl-kpi),
[data-testid="stMarkdown"]:has(.dl-kpi),
[data-testid="stMarkdown"]:has(.dl-kpi) > div,
[data-testid="stMarkdownContainer"]:has(> .dl-kpi) {{ height: 100%; }}
[data-testid="stMarkdown"]:has(.dl-kpi) > div {{ align-items: stretch; }}
[data-testid="stMarkdownContainer"]:has(> .dl-kpi) {{ margin-bottom: 0 !important; width: 100%; }}
.dl-kpi.alerta {{ border-left: 4px solid var(--cor-alerta); }}
.dl-kpi .rot {{ font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: {TEXTO_2}; font-weight: 600; }}
.dl-kpi .val {{ font-family: 'Sora', sans-serif; font-weight: 800; font-size: 26px; color: {NAVY}; line-height: 1.25; margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.dl-kpi .val {{ color: var(--cor-valor, {NAVY}); }}
.dl-kpi.principal .val {{ font-size: 32px; }}
.dl-kpi.alerta .val {{ color: var(--cor-alerta); }}
.dl-kpi .ctx {{ font-size: 12px; color: {TEXTO_2}; margin-top: 4px; line-height: 1.35; }}
.dl-kpi .ctx b {{ color: {NAVY}; font-weight: 600; }}
.seta-up {{ color: {VERDE}; font-weight: 700; }}
.seta-down {{ color: {VERMELHO}; font-weight: 700; }}
.seta-neutra {{ color: {TEXTO_2}; font-weight: 700; }}

/* Tabelas */
.dl-tabela-wrap {{ overflow: auto; border-radius: 8px; border: 1px solid {BORDA}; }}
table.dl-tabela {{ width: 100%; border-collapse: collapse; font-size: 12px; color: {NAVY}; margin: 0 !important; border: none !important; }}
table.dl-tabela thead th {{
  position: sticky; top: 0; z-index: 1; background: {NAVY} !important; color: #fff !important; font-weight: 600;
  padding: 6px 8px !important; text-align: left; white-space: nowrap; font-size: 11.5px; border: none !important;
}}
table.dl-tabela th.num, table.dl-tabela td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.dl-tabela td {{ padding: 4px 8px !important; border: none !important; border-bottom: 1px solid #F0EEF9 !important; white-space: nowrap; line-height: 1.35; }}
table.dl-tabela td.corta {{ overflow: hidden; text-overflow: ellipsis; }}
table.dl-tabela tbody tr:nth-child(even) td {{ background-color: #FAF9FF; }}
table.dl-tabela tr.total td {{ background: {ROXO_CLARO} !important; font-weight: 700; border-top: 2px solid {ROXO}; }}
.dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }}
.barra-cel {{ position: relative; min-width: 64px; }}
.barra-cel .fundo {{ position: absolute; left: 0; top: 4px; bottom: 4px; background: {ROXO_CLARO}; border-radius: 3px; }}
.barra-cel .fundo i {{ display: block; height: 100%; background: #C9C1FF; border-radius: 3px; }}
.barra-cel span {{ position: relative; padding-right: 4px; }}

/* Lista "Precisa de atenção" */
.dl-atencao {{ list-style: none; padding: 0; margin: 2px 0 0 0; }}
.dl-atencao li {{ display: flex; gap: 10px; align-items: flex-start; padding: 8px 0; border-bottom: 1px solid #F0EEF9; }}
.dl-atencao li:last-child {{ border-bottom: none; }}
.dl-atencao .ic {{ flex: 0 0 auto; width: 10px; height: 10px; border-radius: 50%; margin-top: 4px; }}
.dl-atencao .tx {{ flex: 1; min-width: 0; }}
.dl-atencao .t1 {{ font-size: 13px; font-weight: 600; color: {NAVY}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.dl-atencao .t2 {{ font-size: 12px; color: {TEXTO_2}; }}
.dl-atencao .vl {{ font-family: 'Sora', sans-serif; font-weight: 700; font-size: 13px; color: {NAVY}; white-space: nowrap; text-align: right; }}
.dl-atencao .vl small {{ display: block; font-family: 'Inter'; font-weight: 600; font-size: 11px; }}

.dl-legenda-lista {{ list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 18px; }}
.dl-legenda-lista li {{ display: flex; gap: 10px; align-items: flex-start; }}
.dl-legenda-lista .dot {{ flex: 0 0 auto; width: 12px; height: 12px; border-radius: 50%; margin-top: 4px; }}
.dl-legenda-lista .nome {{ font-size: 14px; font-weight: 600; color: {NAVY}; line-height: 1.35; }}
.dl-legenda-lista .num {{ font-size: 14px; color: {TEXTO_2}; line-height: 1.4; }}
.dl-legenda-lista .num b {{ color: {NAVY}; font-weight: 700; }}
.dl-legenda-valores {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px 16px; font-size: 12px; color: {TEXTO_2}; margin-top: 4px; }}
.dl-legenda-valores b {{ color: {NAVY}; font-weight: 600; }}

.dl-vazio {{ padding: 28px 8px; text-align: center; color: {TEXTO_2}; font-size: 13px; background: {FUNDO}; border-radius: 8px; border: 1px dashed {BORDA}; }}

/* Rodapé */
.dl-rodape {{ display: flex; justify-content: space-between; align-items: center; padding: 12px 4px 4px 4px; border-top: 1px solid {BORDA}; margin-top: 8px; font-size: 12px; color: {TEXTO_2}; }}
.dl-rodape img {{ height: 24px; }}
.dl-aviso-marca {{ display: block; margin-top: 3px; font-size: 11.5px; color: {TEXTO_2}; }}
.dl-aviso-marca b {{ color: {ROSA_MARCA}; font-weight: 600; }}

/* Telas estreitas: empilha na ordem do Z */
@media (max-width: 900px) {{
  [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; }}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{ min-width: 100% !important; flex: 1 1 100% !important; }}
  .dl-header {{ flex-wrap: wrap; gap: 12px; }}
  .dl-titulo {{ border-left: none; padding-left: 0; }}
}}
</style>
"""


def injetar_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    fixar_idioma()


# O Streamlit marca a página como inglês (<html lang="en">). O Chrome então oferece
# "traduzir" para português e estraga textos como "R$ 40,4 mi" (vira "milhões") e
# "Data-base" (vira "Banco de dados"). Marcamos a página como pt-BR e pedimos sem tradução.
_JS_IDIOMA = """<script>
(function () {
  const h = document.documentElement;
  h.lang = "pt-BR";
  h.setAttribute("translate", "no");
  h.classList.add("notranslate");
  if (!document.querySelector('meta[name="google"]')) {
    const m = document.createElement("meta");
    m.name = "google"; m.content = "notranslate";
    document.head.appendChild(m);
  }
})();
</script>"""


def fixar_idioma() -> None:
    with st.container(key="dl_idioma"):
        st.html(_JS_IDIOMA, unsafe_allow_javascript=True)


@lru_cache(maxsize=None)
def _img_b64(nome: str) -> str:
    return base64.b64encode((ASSETS / nome).read_bytes()).decode("ascii")


def _img(nome: str, classe: str = "", alt: str = "") -> str:
    return f'<img class="{classe}" alt="{esc(alt)}" src="data:image/png;base64,{_img_b64(nome)}"/>'


# ---------------------------------------------------------------------------
# Cabeçalho, rodapé e títulos de card
# ---------------------------------------------------------------------------
def cabecalho(titulo: str, pergunta: str, data_base, n_filtros_ativos: int = 0) -> None:
    ativos = (f'<span class="ativos">{n_filtros_ativos} filtro{"s" if n_filtros_ativos > 1 else ""} ativo'
              f'{"s" if n_filtros_ativos > 1 else ""}</span>') if n_filtros_ativos else ""
    st.markdown(
        f"""
<div class="dl-header">
  <div class="dl-marca">
    <div class="dl-marca-logos">{_img("datalyse_simbolo.png", "simb", "Datalyse")}{_img("datalyse_wordmark_branco.png", "word", "Datalyse")}</div>
    <div class="dl-tagline">DADOS · SISTEMAS · AUTOMAÇÃO</div>
  </div>
  <div class="dl-titulo"><h1>{esc(titulo)}</h1><p>{esc(pergunta)}</p></div>
  <div class="dl-database">Data-base<b>{fmt_data(data_base)}</b>{ativos}</div>
</div>
<div class="dl-linha"></div>
""",
        unsafe_allow_html=True,
    )


def rodape(data_base) -> None:
    st.markdown(
        f"""<div class="dl-rodape"><span>Datalyse · Dados fictícios para demonstração · Data-base {fmt_data(data_base)}
        <span class="dl-aviso-marca"><b>Identidade visual Datalyse para apresentação.</b>
        Após a contratação, o painel recebe as cores e o logo da sua empresa.</span></span>
        {_img("datalyse_simbolo.png", alt="Datalyse")}</div>""",
        unsafe_allow_html=True,
    )


def titulo_card(titulo: str, subtitulo: str | None = None) -> None:
    sub = f'<p class="dl-card-sub">{esc(subtitulo)}</p>' if subtitulo else ""
    st.markdown(f'<p class="dl-card-titulo">{esc(titulo)}</p>{sub}', unsafe_allow_html=True)


def sem_dados(msg: str = "Sem dados para os filtros selecionados") -> None:
    st.markdown(f'<div class="dl-vazio">{esc(msg)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------
def seta(variacao: float, bom_quando_sobe: bool = True) -> str:
    """▲ 3,2% (verde se for bom) / ▼ 1,0% (vermelho se for ruim)."""
    if _vazio(variacao):
        return ""
    if abs(variacao) < 0.0005:
        return f'<span class="seta-neutra">● {fmt_pct(0)}</span>'
    sobe = variacao > 0
    bom = sobe == bom_quando_sobe
    classe = "seta-up" if bom else "seta-down"
    return f'<span class="{classe}">{"▲" if sobe else "▼"} {fmt_pct(abs(variacao))}</span>'


def card_kpi(rotulo: str, valor: str, contexto: str = "", tipo: str = "normal", cor_alerta: str = VERMELHO,
             dica: str | None = None, cor_valor: str | None = None) -> None:
    """tipo: 'principal' (topo esquerdo do Z), 'normal' ou 'alerta' (topo direito, borda colorida).

    cor_valor: só quando a cor tem significado (roxo = faturado/receita, rosa = glosa...).
    """
    if tipo == "alerta":
        estilo = f' style="--cor-alerta:{cor_alerta}"'
    elif cor_valor:
        estilo = f' style="--cor-valor:{cor_valor}"'
    else:
        estilo = ""
    titulo = f' title="{esc(dica)}"' if dica else ""
    st.markdown(
        f'<div class="dl-kpi {tipo}"{estilo}{titulo}><div class="rot">{esc(rotulo)}</div>'
        f'<div class="val">{valor}</div><div class="ctx">{contexto}</div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Lista "Precisa de atenção"
# ---------------------------------------------------------------------------
def legenda_lista(itens: list[dict]) -> None:
    """Legenda em lista: bolinha da cor, nome e, embaixo, valor e % em negrito. itens: cor, nome, valor, pct."""
    linhas = "".join(
        f'<li><span class="dot" style="background:{it["cor"]}"></span><div>'
        f'<div class="nome">{esc(it["nome"])}</div>'
        f'<div class="num"><b>{esc(it["valor"])}</b> · <b>{esc(it["pct"])}</b></div></div></li>'
        for it in itens)
    st.markdown(f'<ul class="dl-legenda-lista">{linhas}</ul>', unsafe_allow_html=True)


def lista_atencao(itens: list[dict], vazio: str = "Nada pendente para os filtros selecionados.",
                  limite: int = 5) -> None:
    """itens: dicts com cor, titulo, detalhe, valor e (opcional) valor_sub."""
    if not itens:
        st.markdown(f'<div class="dl-vazio">✓ {esc(vazio)}</div>', unsafe_allow_html=True)
        return
    linhas = []
    for it in itens[:limite]:
        sub = f'<small style="color:{it["cor"]}">{esc(it["valor_sub"])}</small>' if it.get("valor_sub") else ""
        linhas.append(
            f'<li><span class="ic" style="background:{it["cor"]}"></span>'
            f'<div class="tx"><div class="t1" title="{esc(it["titulo"])}">{esc(it["titulo"])}</div>'
            f'<div class="t2">{esc(it["detalhe"])}</div></div>'
            f'<div class="vl">{esc(it["valor"])}{sub}</div></li>'
        )
    st.markdown(f'<ul class="dl-atencao">{"".join(linhas)}</ul>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Tabela HTML (equivale à Tabela/Matriz do Power BI com formatação condicional)
# ---------------------------------------------------------------------------
def _hex_rgb(cor: str) -> tuple[int, int, int]:
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


def cor_calor(valor: float, maximo: float, cor: str = VERMELHO) -> str:
    """Fundo do mapa de calor: transparência proporcional ao valor."""
    if _vazio(valor) or not maximo or valor <= 0:
        return "transparent"
    r, g, b = _hex_rgb(cor)
    alfa = 0.08 + 0.62 * min(valor / maximo, 1)
    return f"rgba({r},{g},{b},{alfa:.2f})"


def tabela_html(df: pd.DataFrame, colunas: list[dict], altura_max: int | None = None,
                linha_total: dict | None = None) -> None:
    """Renderiza uma tabela no padrão do painel.

    Cada coluna: {"campo", "rotulo", "tipo"} com tipo em
    texto | moeda | moeda_curta | pct | int | data | dias | barra_pct | status | margem | calor.
    Opcionais: "cores" (status), "max" (calor), "cor" (calor).
    """
    if df is None or df.empty:
        sem_dados()
        return

    def celula(c: dict, v, linha) -> str:
        t = c.get("tipo", "texto")
        if t == "moeda":
            return f'<td class="num">{fmt_moeda(v)}</td>'
        if t == "moeda_curta":
            return f'<td class="num">{fmt_moeda_curta(v)}</td>'
        if t == "moeda0":
            cor = f' style="color:{VERMELHO}"' if not _vazio(v) and v < 0 else ""
            return f'<td class="num"{cor}>{fmt_moeda(v, 0)}</td>'
        if t == "pct":
            return f'<td class="num">{fmt_pct(v)}</td>'
        if t == "int":
            return f'<td class="num">{fmt_int(v)}</td>'
        if t == "dias":
            return f'<td class="num">{fmt_int(v)}</td>'
        if t == "data":
            return f"<td>{fmt_data(v)}</td>"
        if t == "barra_pct":
            larg = 0 if _vazio(v) else max(0, min(float(v), 1)) * 100
            return (f'<td class="num barra-cel"><div class="fundo" style="width:100%"><i style="width:{larg:.1f}%"></i></div>'
                    f'<span>{fmt_pct(v)}</span></td>')
        if t == "status":
            cor = c.get("cores", {}).get(v, NEUTRO)
            return f'<td><span class="dot" style="background:{cor}"></span>{esc(v)}</td>'
        if t == "margem":
            cor = cor_margem(v)
            return f'<td class="num"><span class="dot" style="background:{cor}"></span><b style="color:{NAVY}">{fmt_pct(v)}</b></td>'
        if t == "calor":
            fundo = cor_calor(v, c.get("max", 0), c.get("cor", VERMELHO))
            txt = fmt_moeda_curta(v) if not _vazio(v) and v else TRACO
            return f'<td class="num" style="background:{fundo}">{txt}</td>'
        if c.get("largura"):
            return (f'<td class="corta" style="max-width:{c["largura"]}px" title="{esc(v)}">'
                    f'{esc(v) if not _vazio(v) else TRACO}</td>')
        return f"<td>{esc(v) if not _vazio(v) else TRACO}</td>"

    num = {"moeda", "moeda0", "moeda_curta", "pct", "int", "dias", "barra_pct", "margem", "calor"}
    cab = "".join(f'<th class="{"num" if c.get("tipo") in num else ""}">{esc(c["rotulo"])}</th>' for c in colunas)
    corpo = []
    for _, linha in df.iterrows():
        corpo.append("<tr>" + "".join(celula(c, linha[c["campo"]], linha) for c in colunas) + "</tr>")
    if linha_total:
        tds = []
        for c in colunas:
            v = linha_total.get(c["campo"], "")
            tipo = c.get("tipo", "texto")
            if tipo == "calor":
                tds.append(f'<td class="num">{fmt_moeda_curta(v) if v else TRACO}</td>')
            elif tipo in ("status",):
                tds.append(f"<td>{esc(v)}</td>")
            elif v == "":
                tds.append("<td></td>")
            else:
                tds.append(celula(c, v, linha_total))
        corpo.append('<tr class="total">' + "".join(tds) + "</tr>")
    estilo = f' style="max-height:{altura_max}px"' if altura_max else ""
    st.markdown(
        f'<div class="dl-tabela-wrap"{estilo}><table class="dl-tabela"><thead><tr>{cab}</tr></thead>'
        f'<tbody>{"".join(corpo)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


def nome_empresa_curto(nome: str) -> str:
    """'Alfa Tech Soluções Ltda (fictícia)' -> 'Alfa Tech Soluções' (só para exibição)."""
    s = str(nome).replace("(fictícia)", "").strip()
    for suf in (" Ltda", " S.A.", " SA", " ME", " EIRELI"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s.strip()
