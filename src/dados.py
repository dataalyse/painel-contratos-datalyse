"""Camada de dados do Painel de Contratos Públicos · Datalyse.

Lê o Excel, usa apenas as colunas de entrada e recalcula todas as colunas
derivadas em pandas (ver docs/02_DADOS.md). Não depende do Streamlit.

Uso pela linha de comando:
    python -m src.dados --exportar saida/
"""
from __future__ import annotations

import argparse
import os
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Fonte de dados (configurável)
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_EXCEL = Path(
    os.environ.get("DATALYSE_EXCEL", RAIZ / "data" / "Modelo_Contratos_Publicos_Datalyse.xlsx")
)

# ---------------------------------------------------------------------------
# Colunas de entrada de cada aba (o resto é recalculado)
# ---------------------------------------------------------------------------
COLS_EMPRESAS = ["ID_Empresa", "Empresa", "Regime_Tributario", "UF_Sede"]
COLS_CONTRATOS = [
    "ID_Contrato", "Numero_Contrato", "ID_Empresa", "Orgao_Contratante", "Esfera", "UF",
    "Objeto", "Cessao_Mao_de_Obra", "Modalidade", "Data_Assinatura", "Inicio_Vigencia",
    "Fim_Vigencia", "Valor_Mensal_Estimado", "Valor_Global_Original", "Faturado_Ate_2025",
    "Indice_Reajuste", "Garantia_Contratual_Perc", "Prazo_Pagamento_Dias", "Gestor_Interno",
]
COLS_ADITIVOS = ["ID_Aditivo", "ID_Contrato", "Instrumento", "Tipo", "Data", "Valor_Impacto", "Descricao"]
COLS_MEDICOES = [
    "ID_Medicao", "ID_Contrato", "Competencia", "Valor_Medido", "Valor_Glosa", "Numero_NF",
    "Data_Emissao_NF", "Data_Atesto_Liquidacao", "Data_Recebimento",
]
COLS_CUSTOS = [
    "ID_Custo", "ID_Contrato", "Competencia", "Custo_Pessoal", "Encargos_Trabalhistas",
    "Custos_Operacionais", "Subcontratacao", "Despesas_Admin_Rateadas",
]

# Ordem de exibição das faixas de aging e dos status
FAIXAS_AGING = ["Recebido", "Aguardando atesto", "A vencer", "1–30 dias", "31–60 dias", "61–90 dias", "+90 dias"]
STATUS_RECEBIMENTO = ["Recebido", "A vencer", "Atrasado", "Aguardando atesto"]
STATUS_CONTRATO = ["Vigente", "Vence em até 90 dias", "Encerrado"]
ESFERAS = ["Federal", "Estadual", "Municipal"]

# ---------------------------------------------------------------------------
# Premissas (lidas pelo rótulo da coluna A, nunca pelo número da linha)
# ---------------------------------------------------------------------------
# chave -> trecho do rótulo (sem acentos, minúsculo)
ROTULOS_PREMISSAS = {
    "DataBase": "data-base",
    "RetFed_Total": "retencao federal total",
    "RetIR_Fed": "retencao federal - ir",
    "RetCSLL_Fed": "retencao federal - csll",
    "RetCOFINS_Fed": "retencao federal - cofins",
    "RetPIS_Fed": "retencao federal - pis",
    "RetIR_EstMun": "retencao de ir por estados e municipios",
    "RetINSS": "retencao inss",
    "RetISS": "retencao iss",
    "RetContaVinc": "conta vinculada",
    "AliqDeducoes": "impostos sobre a receita",
}


def _normalizar(texto: object) -> str:
    """Minúsculo, sem acentos e com travessões trocados por hífen."""
    s = str(texto).replace("–", "-").replace("—", "-")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().split())


def _para_data(serie: pd.Series) -> pd.Series:
    """Converte datas do Excel (datetime ou número serial) para datetime64."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie.dt.normalize()
    numerica = pd.to_numeric(serie, errors="coerce")
    if numerica.notna().sum() == serie.notna().sum():
        return pd.to_datetime(numerica, unit="D", origin="1899-12-30")
    return pd.to_datetime(serie, errors="coerce", dayfirst=True).dt.normalize()


def arred(valores) -> np.ndarray:
    """ROUND(x; 2) do Excel: arredonda metade para longe do zero."""
    v = np.asarray(valores, dtype=float)
    return np.sign(v) * np.floor(np.abs(v) * 100 + 0.5 + 1e-9) / 100


def ler_premissas(caminho: Path | str = CAMINHO_EXCEL) -> dict:
    bruto = pd.read_excel(caminho, sheet_name="Premissas", header=None, usecols="A:B", engine="openpyxl")
    valores: dict[str, object] = {}
    for rotulo, valor in zip(bruto.iloc[:, 0], bruto.iloc[:, 1]):
        if pd.isna(rotulo):
            continue
        r = _normalizar(rotulo)
        for chave, trecho in ROTULOS_PREMISSAS.items():
            if chave not in valores and trecho in r:
                valores[chave] = valor
                break

    # A retenção federal total é fórmula no Excel: se vier sem valor em cache, recalcula.
    componentes_fed = ["RetIR_Fed", "RetCSLL_Fed", "RetCOFINS_Fed", "RetPIS_Fed"]
    if pd.isna(valores.get("RetFed_Total", np.nan)) and all(k in valores for k in componentes_fed):
        valores["RetFed_Total"] = sum(float(valores[k]) for k in componentes_fed)
    obrigatorias = ["DataBase", "RetFed_Total", "RetIR_EstMun", "RetINSS", "RetISS", "RetContaVinc", "AliqDeducoes"]
    faltando = [k for k in obrigatorias if k not in valores or pd.isna(valores[k])]
    if faltando:
        raise ValueError(f"Premissas não encontradas na aba 'Premissas': {faltando}")

    premissas = {k: float(v) for k, v in valores.items() if k != "DataBase" and not pd.isna(v)}
    premissas["DataBase"] = _para_data(pd.Series([valores["DataBase"]])).iloc[0]
    return premissas


# ---------------------------------------------------------------------------
# Leitura das abas
# ---------------------------------------------------------------------------
def _ler_aba(caminho: Path | str, aba: str, colunas: list[str]) -> pd.DataFrame:
    df = pd.read_excel(caminho, sheet_name=aba, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    faltando = [c for c in colunas if c not in df.columns]
    if faltando:
        raise ValueError(f"Aba '{aba}' sem as colunas de entrada {faltando}")
    df = df[colunas].copy()
    return df.dropna(how="all")


def _recalcular_contratos(con: pd.DataFrame, adt: pd.DataFrame, med: pd.DataFrame, data_base: pd.Timestamp) -> pd.DataFrame:
    con = con.copy()
    aditivos = adt.groupby("ID_Contrato")["Valor_Impacto"].sum()
    faturado = med.groupby("ID_Contrato")["Valor_Faturado"].sum()
    con["Valor_Aditivos"] = con["ID_Contrato"].map(aditivos).fillna(0.0)
    con["Valor_Global_Atualizado"] = con["Valor_Global_Original"] + con["Valor_Aditivos"]
    con["Faturado_2026"] = con["ID_Contrato"].map(faturado).fillna(0.0).round(2)
    con["Saldo_Contratual"] = (con["Valor_Global_Atualizado"] - con["Faturado_Ate_2025"] - con["Faturado_2026"]).round(2)
    executado = con["Faturado_Ate_2025"] + con["Faturado_2026"]
    con["Perc_Executado"] = np.where(con["Valor_Global_Atualizado"] == 0, 0.0,
                                     executado / con["Valor_Global_Atualizado"].replace(0, np.nan))
    con["Dias_Para_Fim_Vigencia"] = (con["Fim_Vigencia"] - data_base).dt.days.astype(int)
    dias = con["Dias_Para_Fim_Vigencia"]
    con["Status_Contrato"] = np.select([dias < 0, dias <= 90], ["Encerrado", "Vence em até 90 dias"], "Vigente")
    ordem = [
        "ID_Contrato", "Numero_Contrato", "ID_Empresa", "Orgao_Contratante", "Esfera", "UF", "Objeto",
        "Cessao_Mao_de_Obra", "Modalidade", "Data_Assinatura", "Inicio_Vigencia", "Fim_Vigencia",
        "Valor_Mensal_Estimado", "Valor_Global_Original", "Valor_Aditivos", "Valor_Global_Atualizado",
        "Faturado_Ate_2025", "Faturado_2026", "Saldo_Contratual", "Perc_Executado", "Dias_Para_Fim_Vigencia",
        "Indice_Reajuste", "Garantia_Contratual_Perc", "Prazo_Pagamento_Dias", "Gestor_Interno", "Status_Contrato",
    ]
    return con[ordem]


def _vencimento(med: pd.DataFrame) -> pd.Series:
    """Data_Vencimento: 10 dias úteis (WORKDAY do Excel) ou atesto + prazo em dias corridos."""
    atesto = med["Data_Atesto_Liquidacao"]
    prazo = med["Prazo_Pagamento_Dias"]
    venc = pd.Series(pd.NaT, index=med.index, dtype="datetime64[ns]")

    uteis = atesto.notna() & (prazo == 10)
    if uteis.any():
        dias = atesto[uteis].values.astype("datetime64[D]")
        venc[uteis] = pd.to_datetime(np.busday_offset(dias, 10, roll="backward"))

    corridos = atesto.notna() & (prazo != 10)
    venc[corridos] = atesto[corridos] + pd.to_timedelta(prazo[corridos], unit="D")
    return venc


def _recalcular_medicoes(med: pd.DataFrame, con: pd.DataFrame, p: dict) -> pd.DataFrame:
    med = med.copy()
    base = p["DataBase"]
    med = med.merge(con[["ID_Contrato", "Esfera", "Cessao_Mao_de_Obra", "Prazo_Pagamento_Dias"]],
                    on="ID_Contrato", how="left", validate="many_to_one")

    med["Valor_Faturado"] = arred(med["Valor_Medido"] - med["Valor_Glosa"])
    med["Data_Vencimento"] = _vencimento(med)

    fat = med["Valor_Faturado"]
    cessao = med["Cessao_Mao_de_Obra"].eq("Sim")
    federal = med["Esfera"].eq("Federal")
    municipal = med["Esfera"].eq("Municipal")

    med["Ret_Tributos_Federais"] = arred(fat * np.where(federal, p["RetFed_Total"], p["RetIR_EstMun"]))
    med["Ret_INSS"] = np.where(cessao, arred(fat * p["RetINSS"]), 0.0)
    med["Ret_ISS"] = np.where(municipal, arred(fat * p["RetISS"]), 0.0)
    med["Ret_Conta_Vinculada"] = np.where(cessao, arred(fat * p["RetContaVinc"]), 0.0)
    med["Total_Retencoes"] = arred(med[["Ret_Tributos_Federais", "Ret_INSS", "Ret_ISS", "Ret_Conta_Vinculada"]].sum(axis=1))
    med["Valor_Liquido_a_Receber"] = arred(fat - med["Total_Retencoes"])

    recebido = med["Data_Recebimento"].notna()
    med["Valor_Recebido"] = np.where(recebido, med["Valor_Liquido_a_Receber"], 0.0)
    med["Saldo_a_Receber"] = arred(med["Valor_Liquido_a_Receber"] - med["Valor_Recebido"])

    sem_atesto = med["Data_Atesto_Liquidacao"].isna()
    vencido = base > med["Data_Vencimento"]
    med["Status_Recebimento"] = np.select(
        [recebido, sem_atesto, vencido], ["Recebido", "Aguardando atesto", "Atrasado"], "A vencer"
    )
    atrasado = med["Status_Recebimento"].eq("Atrasado")
    med["Dias_de_Atraso"] = np.where(atrasado, (base - med["Data_Vencimento"]).dt.days, 0).astype(int)

    d = med["Dias_de_Atraso"]
    med["Faixa_Aging"] = np.select(
        [
            med["Status_Recebimento"].eq("Recebido"),
            med["Status_Recebimento"].eq("Aguardando atesto"),
            d == 0, d <= 30, d <= 60, d <= 90,
        ],
        ["Recebido", "Aguardando atesto", "A vencer", "1–30 dias", "31–60 dias", "61–90 dias"],
        "+90 dias",
    )
    med["Dias_Emissao_ao_Recebimento"] = (med["Data_Recebimento"] - med["Data_Emissao_NF"]).dt.days.astype("Float64")

    ordem = [
        "ID_Medicao", "ID_Contrato", "Competencia", "Valor_Medido", "Valor_Glosa", "Valor_Faturado",
        "Numero_NF", "Data_Emissao_NF", "Data_Atesto_Liquidacao", "Data_Vencimento", "Esfera",
        "Cessao_Mao_de_Obra", "Ret_Tributos_Federais", "Ret_INSS", "Ret_ISS", "Ret_Conta_Vinculada",
        "Total_Retencoes", "Valor_Liquido_a_Receber", "Data_Recebimento", "Valor_Recebido",
        "Saldo_a_Receber", "Status_Recebimento", "Dias_de_Atraso", "Faixa_Aging", "Dias_Emissao_ao_Recebimento",
    ]
    return med[ordem]


def _recalcular_custos(cus: pd.DataFrame) -> pd.DataFrame:
    cus = cus.copy()
    partes = ["Custo_Pessoal", "Encargos_Trabalhistas", "Custos_Operacionais", "Subcontratacao"]
    cus["Total_Custos_Diretos"] = arred(cus[partes].sum(axis=1))
    return cus[["ID_Custo", "ID_Contrato", "Competencia", *partes, "Total_Custos_Diretos", "Despesas_Admin_Rateadas"]]


MESES_ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def criar_calendario(inicio: str = "2026-01-01", fim: str = "2026-12-01") -> pd.DataFrame:
    datas = pd.date_range(inicio, fim, freq="MS")
    return pd.DataFrame({
        "Data": datas,
        "Ano": datas.year,
        "Mes": datas.month,
        "Mes_Nome": [MESES_ABREV[m - 1] for m in datas.month],
        "Mes_Ano": [f"{MESES_ABREV[d.month - 1]}/{str(d.year)[2:]}" for d in datas],
        "Trimestre": [f"T{(m - 1) // 3 + 1}" for m in datas.month],
    })


# ---------------------------------------------------------------------------
# Ponto de entrada da camada de dados
# ---------------------------------------------------------------------------
def carregar_modelo(caminho: Path | str | None = None) -> dict:
    """Lê o Excel e devolve as tabelas tratadas e as premissas.

    Retorna um dicionário com dEmpresas, dContratos, fMedicoes, fCustos,
    fAditivos, dCalendario (DataFrames) e premissas (dict).
    """
    caminho = Path(caminho or CAMINHO_EXCEL)
    premissas = ler_premissas(caminho)

    emp = _ler_aba(caminho, "dEmpresas", COLS_EMPRESAS)
    con = _ler_aba(caminho, "dContratos", COLS_CONTRATOS)
    adt = _ler_aba(caminho, "fAditivos", COLS_ADITIVOS)
    med = _ler_aba(caminho, "fMedicoes", COLS_MEDICOES)
    cus = _ler_aba(caminho, "fCustos", COLS_CUSTOS)

    for col in ["Data_Assinatura", "Inicio_Vigencia", "Fim_Vigencia"]:
        con[col] = _para_data(con[col])
    adt["Data"] = _para_data(adt["Data"])
    for col in ["Competencia", "Data_Emissao_NF", "Data_Atesto_Liquidacao", "Data_Recebimento"]:
        med[col] = _para_data(med[col])
    cus["Competencia"] = _para_data(cus["Competencia"])

    for df, cols in [
        (con, ["Valor_Mensal_Estimado", "Valor_Global_Original", "Faturado_Ate_2025", "Prazo_Pagamento_Dias"]),
        (adt, ["Valor_Impacto"]),
        (med, ["Valor_Medido", "Valor_Glosa"]),
        (cus, ["Custo_Pessoal", "Encargos_Trabalhistas", "Custos_Operacionais", "Subcontratacao", "Despesas_Admin_Rateadas"]),
    ]:
        for c in cols:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    con["Prazo_Pagamento_Dias"] = con["Prazo_Pagamento_Dias"].astype(int)

    med = _recalcular_medicoes(med, con, premissas)
    con = _recalcular_contratos(con, adt, med, premissas["DataBase"])
    cus = _recalcular_custos(cus)

    return {
        "dEmpresas": emp.reset_index(drop=True),
        "dContratos": con.reset_index(drop=True),
        "fMedicoes": med.reset_index(drop=True),
        "fCustos": cus.reset_index(drop=True),
        "fAditivos": adt.reset_index(drop=True),
        "dCalendario": criar_calendario(),
        "premissas": premissas,
    }


TABELAS_EXPORTACAO = ["dEmpresas", "dContratos", "fMedicoes", "fCustos", "fAditivos", "dCalendario"]


def exportar_csv(modelo: dict, pasta: Path | str) -> list[Path]:
    """Grava as tabelas tratadas em CSV para o Power BI.

    UTF-8 com BOM, separador ';', decimal ',' e datas em ISO (aaaa-mm-dd),
    que o Power BI reconhece em qualquer localidade.
    """
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    gravados = []
    for nome in TABELAS_EXPORTACAO:
        destino = pasta / f"{nome}.csv"
        modelo[nome].to_csv(destino, sep=";", decimal=",", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
        gravados.append(destino)
    prem = {k: (v.strftime("%Y-%m-%d") if isinstance(v, pd.Timestamp) else v) for k, v in modelo["premissas"].items()}
    destino = pasta / "Premissas.csv"
    pd.DataFrame([prem]).to_csv(destino, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    gravados.append(destino)
    return gravados


def main() -> None:
    parser = argparse.ArgumentParser(description="Trata o Excel de contratos e exporta CSVs para o Power BI.")
    parser.add_argument("--exportar", metavar="PASTA", help="pasta de destino dos CSVs")
    parser.add_argument("--excel", metavar="ARQUIVO", help="caminho do Excel (padrão: data/...)")
    args = parser.parse_args()

    modelo = carregar_modelo(args.excel)
    for nome in TABELAS_EXPORTACAO:
        print(f"{nome:<12} {len(modelo[nome]):>4} linhas")
    if args.exportar:
        for arq in exportar_csv(modelo, args.exportar):
            print(f"gravado: {arq}")


if __name__ == "__main__":
    main()
