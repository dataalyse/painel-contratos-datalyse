# 05 · Equivalência com o Power BI

Objetivo: se o cliente escolher Power BI, recriar o painel sem redesenhar nada. Cada visual do Python tem um par nativo.

## Visuais
| Python (Plotly/Streamlit) | Power BI |
|---|---|
| Card de KPI | Cartão (novo) / Cartão de várias linhas |
| Colunas agrupadas + linha (Faturado x Recebido) | Gráfico de linhas e colunas agrupadas |
| Barras horizontais ordenadas | Gráfico de barras agrupadas |
| Barra 100% empilhada | Gráfico de barras 100% empilhadas |
| Cascata da DRE (`go.Waterfall`) | Gráfico de cascata |
| Aging em colunas | Gráfico de colunas empilhadas/agrupadas |
| Matriz órgão × aging com mapa de calor | Matriz + formatação condicional (cor de fundo) |
| Tabela com barra de % na célula | Tabela + formatação condicional (barras de dados) |
| Status com bolinha | Tabela + formatação condicional (ícones) |
| Linha com faixa-meta | Gráfico de linhas + linhas constantes (painel Análise) |
| Barra de filtros | Segmentações de dados (slicers) sincronizadas entre páginas |
| Abas | Páginas do relatório + navegador de páginas |
| "Precisa de atenção" | Tabela filtrada por Top N / Status |

## Modelo no Power BI
- Importar os CSVs de `python -m src.dados --exportar saida/` (ou o próprio Excel, recriando as colunas no Power Query).
- Relações 1:N, filtro em direção única: dEmpresas → dContratos → fMedicoes / fCustos / fAditivos; dCalendario → fMedicoes[Competencia] e fCustos[Competencia].
- Tabela `Premissas` de uma linha com as alíquotas.

## Medidas DAX (espelham `metricas.py`)
```DAX
Receita Bruta        = SUM ( fMedicoes[Valor_Faturado] )
Valor Medido         = SUM ( fMedicoes[Valor_Medido] )
Glosas               = SUM ( fMedicoes[Valor_Glosa] )
% Glosa              = DIVIDE ( [Glosas], [Valor Medido] )
Retenções            = SUM ( fMedicoes[Total_Retencoes] )
Líquido a Receber    = SUM ( fMedicoes[Valor_Liquido_a_Receber] )
Recebido             = SUM ( fMedicoes[Valor_Recebido] )
A Receber            = SUM ( fMedicoes[Saldo_a_Receber] )
Atrasado             = CALCULATE ( [A Receber], fMedicoes[Status_Recebimento] = "Atrasado" )
% Recebido           = DIVIDE ( [Recebido], [Líquido a Receber] )
Deduções             = [Receita Bruta] * MAX ( Premissas[AliqDeducoes] )
Receita Líquida      = [Receita Bruta] - [Deduções]
Custos Diretos       = SUM ( fCustos[Total_Custos_Diretos] )
Lucro Bruto          = [Receita Líquida] - [Custos Diretos]
Margem Bruta %       = DIVIDE ( [Lucro Bruto], [Receita Bruta] )
Despesas Admin       = SUM ( fCustos[Despesas_Admin_Rateadas] )
Resultado Operacional = [Lucro Bruto] - [Despesas Admin]
Margem Operacional % = DIVIDE ( [Resultado Operacional], [Receita Bruta] )
Prazo Médio Receb.   = AVERAGE ( fMedicoes[Dias_Emissao_ao_Recebimento] )
Saldo Contratual     = SUM ( dContratos[Saldo_Contratual] )
Vencem em 90 dias    = CALCULATE ( COUNTROWS ( dContratos ), dContratos[Status_Contrato] = "Vence em até 90 dias" )
```

## Regra para o código Python
- Nomeie as funções de `metricas.py` com os mesmos nomes das medidas (`receita_bruta`, `recebido`, `atrasado`...).
- No topo de cada gráfico, em `graficos.py`, coloque um comentário `# Power BI: <visual> | eixo: ... | valores: [Medida]`, para guiar a conversão.
- Gere também `docs/MAPA_CONVERSAO.md` ao final: página por página, a lista de visuais com o visual Power BI, campos e medidas usados.
