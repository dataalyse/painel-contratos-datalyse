"""Barra de filtros (slicers sincronizados) e aplicação dos filtros nas tabelas.

Os filtros ficam em st.session_state e valem para todas as páginas.
Dimensões filtram dContratos e propagam para as fatos pelo ID_Contrato;
o período filtra fMedicoes[Competencia] e fCustos[Competencia].
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
import streamlit as st

from src import componentes as c

# chave no session_state -> (rótulo, coluna)
FILTROS_DIMENSAO = {
    "f_empresa": ("Empresa", "ID_Empresa"),
    "f_esfera": ("Esfera", "Esfera"),
    "f_orgao": ("Órgão contratante", "Orgao_Contratante"),
    "f_contrato": ("Contrato", "ID_Contrato"),
    "f_gestor": ("Gestor interno", "Gestor_Interno"),
    "f_modalidade": ("Modalidade", "Modalidade"),
    "f_cessao": ("Cessão de mão de obra", "Cessao_Mao_de_Obra"),
}
FILTROS_LISTA = [*FILTROS_DIMENSAO, "f_status"]


@dataclass
class Contexto:
    """Tabelas já filtradas, como o contexto de filtro do Power BI."""
    modelo: dict
    con: pd.DataFrame
    med: pd.DataFrame
    cus: pd.DataFrame
    # fMedicoes sem o filtro de status de recebimento: base da DRE e das margens.
    # Status (pago, atrasado...) não muda o resultado do contrato; no Power BI as medidas da DRE
    # usam REMOVEFILTERS ( fMedicoes[Status_Recebimento] ).
    med_dre: pd.DataFrame
    emp: pd.DataFrame
    premissas: dict
    inicio: pd.Timestamp
    fim: pd.Timestamp
    meses: list = field(default_factory=list)

    @property
    def aliq(self) -> float:
        return self.premissas["AliqDeducoes"]

    @property
    def data_base(self) -> pd.Timestamp:
        return self.premissas["DataBase"]

    @property
    def periodo_txt(self) -> str:
        if self.inicio == self.fim:
            return c.fmt_mes(self.inicio)
        return f"{c.fmt_mes(self.inicio)} a {c.fmt_mes(self.fim)}"

    def nome_empresa(self, id_empresa: str) -> str:
        nomes = dict(zip(self.emp["ID_Empresa"], self.emp["Empresa"]))
        return c.nome_empresa_curto(nomes.get(id_empresa, id_empresa))

    def rotulo_contrato(self, id_contrato: str) -> str:
        orgaos = dict(zip(self.modelo["dContratos"]["ID_Contrato"], self.modelo["dContratos"]["Orgao_Contratante"]))
        return f"{id_contrato} – {orgaos.get(id_contrato, '')}"


def _meses_disponiveis(modelo: dict) -> list[pd.Timestamp]:
    comp = pd.concat([modelo["fMedicoes"]["Competencia"], modelo["fCustos"]["Competencia"]])
    return sorted(pd.Timestamp(d) for d in comp.dropna().unique())


def _meses_rotulos(modelo: dict) -> dict[str, pd.Timestamp]:
    """{'jan/26': Timestamp('2026-01-01'), ...} em ordem. O slider guarda os rótulos (texto)."""
    return {c.fmt_mes(m_): m_ for m_ in _meses_disponiveis(modelo)}


def _padroes(modelo: dict) -> dict:
    rot = list(_meses_rotulos(modelo))
    return {"f_periodo": (rot[0], rot[-1]), **{k: [] for k in FILTROS_LISTA}}


def _periodo_normalizado(valor, modelo: dict) -> tuple[str, str]:
    """Garante (início, fim) em rótulos válidos e ordenados, mesmo que chegue um valor único."""
    meses = _meses_rotulos(modelo)
    ordem = list(meses)
    padrao = (ordem[0], ordem[-1])
    if isinstance(valor, (list, tuple)):
        valores = [v for v in valor if v in meses]
    else:
        valores = [valor] if valor in meses else []
    if not valores:
        return padrao
    ini, fim = valores[0], valores[-1]
    return (ini, fim) if ordem.index(ini) <= ordem.index(fim) else (fim, ini)


def _periodo_datas(modelo: dict) -> tuple[pd.Timestamp, pd.Timestamp]:
    ini, fim = _periodo_normalizado(st.session_state.get("f_periodo"), modelo)
    meses = _meses_rotulos(modelo)
    return meses[ini], meses[fim]


def inicializar(modelo: dict) -> None:
    for chave, valor in _padroes(modelo).items():
        st.session_state.setdefault(chave, valor)
    atual = st.session_state.get("f_periodo")
    normal = _periodo_normalizado(atual, modelo)
    if atual != normal:
        st.session_state["f_periodo"] = normal


def _sincronizar_periodo(chave_widget: str, modelo: dict) -> None:
    st.session_state["f_periodo"] = _periodo_normalizado(st.session_state.get(chave_widget), modelo)


def _resetar_periodo(modelo: dict) -> None:
    st.session_state["f_periodo"] = _padroes(modelo)["f_periodo"]
    st.session_state["_v_periodo"] = st.session_state.get("_v_periodo", 0) + 1


# Filtros dentro do popover "Mais filtros". O navegador guarda o último valor desses widgets enquanto o
# popover está fechado e o reenviava ao trocar de página, o que trazia de volta um filtro já limpo.
# Por isso eles usam uma key com versão (igual ao período): limpar ou remover um chip troca a versão,
# e o widget nasce de novo a partir do estado oficial (f_status, f_modalidade, f_cessao).
FILTROS_EXTRAS = ("f_status", "f_modalidade", "f_cessao")


def _chave_extra(chave: str) -> str:
    return f"w_{chave}_{st.session_state.get('_v_extras', 0)}"


def _sincronizar_extra(chave: str) -> None:
    st.session_state[chave] = list(st.session_state.get(_chave_extra(chave)) or [])


def _resetar_extras() -> None:
    st.session_state["_v_extras"] = st.session_state.get("_v_extras", 0) + 1


def limpar(modelo: dict) -> None:
    for chave, valor in _padroes(modelo).items():
        st.session_state[chave] = valor
    _resetar_periodo(modelo)
    _resetar_extras()


def _remover(chave: str, valor, modelo: dict) -> None:
    if chave == "f_periodo":
        _resetar_periodo(modelo)
    else:
        st.session_state[chave] = [v for v in st.session_state.get(chave, []) if v != valor]
        if chave in FILTROS_EXTRAS:
            _resetar_extras()


def filtros_ativos(modelo: dict) -> list[tuple[str, object, str]]:
    """Lista de (chave, valor, texto do chip)."""
    ativos = []
    padrao = _padroes(modelo)["f_periodo"]
    ini, fim = _periodo_normalizado(st.session_state.get("f_periodo"), modelo)
    if (ini, fim) != padrao:
        txt = ini if ini == fim else f"{ini}–{fim}"
        ativos.append(("f_periodo", None, f"Período: {txt}"))
    for chave in FILTROS_LISTA:
        for v in st.session_state.get(chave, []):
            txt = v
            if chave == "f_cessao":
                txt = f"Cessão: {v}"
            ativos.append((chave, v, str(txt)))
    return ativos


def barra_filtros(modelo: dict) -> None:
    """Desenha a barra horizontal de filtros, os chips ativos e o botão Limpar."""
    con = modelo["dContratos"]
    emp = modelo["dEmpresas"]
    meses = list(_meses_rotulos(modelo))
    nomes_emp = dict(zip(emp["ID_Empresa"], emp["Empresa"]))
    orgao_por_ct = dict(zip(con["ID_Contrato"], con["Orgao_Contratante"]))

    ativos = filtros_ativos(modelo)
    with st.container(key="barra_filtros"):
        cols = st.columns([1.55, 1.3, 2.45, 1.4, 1.4, 1.3, 1.3, 1.3], gap="small", vertical_alignment="bottom")
        with cols[0]:
            # O slider só fica em modo intervalo se receber `value` como tupla; o estado oficial é f_periodo
            # e a key muda a cada "limpar", para o slider voltar ao padrão.
            chave_w = f"w_periodo_{st.session_state.get('_v_periodo', 0)}"
            st.select_slider("Período (competência)", options=meses, key=chave_w,
                             value=_periodo_normalizado(st.session_state.get("f_periodo"), modelo),
                             on_change=_sincronizar_periodo, args=(chave_w, modelo))
        with cols[1]:
            st.multiselect("Empresa", options=sorted(emp["ID_Empresa"]), key="f_empresa", placeholder="Todas",
                           format_func=lambda e: f"{e} · {c.nome_empresa_curto(nomes_emp.get(e, e))}")
        with cols[2]:
            st.pills("Esfera", options=["Federal", "Estadual", "Municipal"], selection_mode="multi", key="f_esfera")
        with cols[3]:
            st.multiselect("Órgão contratante", options=sorted(con["Orgao_Contratante"].unique()), key="f_orgao",
                           placeholder="Todos")
        with cols[4]:
            st.multiselect("Contrato", options=list(con["ID_Contrato"]), key="f_contrato", placeholder="Todos",
                           format_func=lambda ct: f"{ct} – {orgao_por_ct.get(ct, '')}")
        with cols[5]:
            st.multiselect("Gestor interno", options=sorted(con["Gestor_Interno"].unique()), key="f_gestor",
                           placeholder="Todos")

        with cols[6]:
            extras = sum(bool(st.session_state.get(k)) for k in FILTROS_EXTRAS)
            with st.popover(f"Mais filtros{f' ({extras})' if extras else ''}", width="stretch"):
                st.multiselect("Status de recebimento", options=["Recebido", "A vencer", "Atrasado", "Aguardando atesto"],
                               key=_chave_extra("f_status"), default=st.session_state.get("f_status") or [],
                               on_change=_sincronizar_extra, args=("f_status",), placeholder="Todos")
                st.multiselect("Modalidade", options=sorted(con["Modalidade"].unique()),
                               key=_chave_extra("f_modalidade"), default=st.session_state.get("f_modalidade") or [],
                               on_change=_sincronizar_extra, args=("f_modalidade",), placeholder="Todas")
                st.pills("Cessão de mão de obra", options=["Sim", "Não"], selection_mode="multi",
                         key=_chave_extra("f_cessao"), default=st.session_state.get("f_cessao") or [],
                         on_change=_sincronizar_extra, args=("f_cessao",))
        with cols[7]:
            st.button("Limpar filtros", key="limpar_filtros", on_click=limpar, args=(modelo,),
                      disabled=not ativos, width="stretch", type="primary" if ativos else "secondary")

        if ativos:
            with st.container(horizontal=True, gap="small", vertical_alignment="center", key="linha_chips"):
                st.markdown('<span class="dl-ativos-rotulo">Filtros ativos:</span>', unsafe_allow_html=True)
                for i, (chave, valor, txt) in enumerate(ativos):
                    st.button(f"{txt}  ✕", key=f"chip_{chave}_{i}", on_click=_remover, args=(chave, valor, modelo),
                              help="Remover este filtro")


def aplicar(modelo: dict) -> Contexto:
    ss = st.session_state
    con = modelo["dContratos"]
    mascara = pd.Series(True, index=con.index)
    for chave, (_, coluna) in FILTROS_DIMENSAO.items():
        valores = ss.get(chave) or []
        if valores:
            mascara &= con[coluna].isin(valores)
    con_f = con[mascara]
    ids = set(con_f["ID_Contrato"])

    ini, fim = _periodo_datas(modelo)

    med = modelo["fMedicoes"]
    med_f = med[med["ID_Contrato"].isin(ids) & med["Competencia"].between(ini, fim)]
    med_dre = med_f
    if ss.get("f_status"):
        med_f = med_f[med_f["Status_Recebimento"].isin(ss["f_status"])]
    cus = modelo["fCustos"]
    cus_f = cus[cus["ID_Contrato"].isin(ids) & cus["Competencia"].between(ini, fim)]

    meses = [m for m in _meses_disponiveis(modelo) if ini <= m <= fim]
    return Contexto(modelo=modelo, con=con_f, med=med_f, cus=cus_f, med_dre=med_dre, emp=modelo["dEmpresas"],
                    premissas=modelo["premissas"], inicio=ini, fim=fim, meses=meses)
