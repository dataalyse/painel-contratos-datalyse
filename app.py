"""Painel de Contratos Públicos · Datalyse

Rodar:  streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from src import componentes as c
from src import dados, filtros
from src.paginas import contratos, dre, glosas_retencoes, recebimentos, visao_geral

st.set_page_config(
    page_title="Painel de Contratos · Datalyse",
    page_icon=str(c.ASSETS / "datalyse_simbolo.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

PAGINAS = {
    visao_geral.TITULO: visao_geral,
    contratos.TITULO: contratos,
    recebimentos.TITULO: recebimentos,
    dre.TITULO: dre,
    glosas_retencoes.TITULO: glosas_retencoes,
}
SLUGS = {
    "visao-geral": visao_geral.TITULO,
    "contratos": contratos.TITULO,
    "recebimentos": recebimentos.TITULO,
    "dre": dre.TITULO,
    "glosas-retencoes": glosas_retencoes.TITULO,
}


@st.cache_data(show_spinner="Carregando dados...")
def carregar(caminho: str) -> dict:
    return dados.carregar_modelo(caminho)


def main() -> None:
    c.injetar_css()
    try:
        modelo = carregar(str(dados.CAMINHO_EXCEL))
    except Exception as erro:  # noqa: BLE001 - mostra o problema de leitura de forma amigável
        st.error(f"Não foi possível ler a base de dados em `{dados.CAMINHO_EXCEL}`.\n\n{erro}")
        st.stop()

    filtros.inicializar(modelo)
    if "pagina" not in st.session_state:  # link direto: ?pagina=contratos
        pedida = SLUGS.get(str(st.query_params.get("pagina", "")).lower())
        st.session_state["pagina"] = pedida or visao_geral.TITULO
    if not st.session_state.get("pagina"):  # segmented_control permite desmarcar: volta para a página anterior
        st.session_state["pagina"] = st.session_state.get("_ultima_pagina", visao_geral.TITULO)
    st.session_state["_ultima_pagina"] = st.session_state["pagina"]
    pagina = PAGINAS[st.session_state["pagina"]]
    st.query_params["pagina"] = next(s for s, t in SLUGS.items() if t == pagina.TITULO)

    # ① ② Cabeçalho
    c.cabecalho(pagina.TITULO, pagina.PERGUNTA, modelo["premissas"]["DataBase"],
                n_filtros_ativos=len(filtros.filtros_ativos(modelo)))

    # Navegação entre páginas (abas)
    st.segmented_control("Página", options=list(PAGINAS), key="pagina", label_visibility="collapsed")

    # Barra de filtros (igual em todas as páginas)
    filtros.barra_filtros(modelo)
    ctx = filtros.aplicar(modelo)

    if ctx.con.empty:
        c.sem_dados("Nenhum contrato atende aos filtros selecionados. Use “Limpar filtros” para recomeçar.")
    else:
        pagina.render(ctx)

    c.rodape(modelo["premissas"]["DataBase"])


main()
