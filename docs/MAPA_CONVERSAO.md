# Mapa de conversão para o Power BI

Visual por visual, o que usar no Power BI para recriar o painel sem redesenhar nada.
As medidas básicas estão em `05_POWER_BI.md`. As medidas extras usadas aqui estão no fim deste arquivo.

## Preparação do modelo

1. Gere os CSVs: `python -m src.dados --exportar saida/`.
2. **Obter dados → Texto/CSV** para cada arquivo (origem do arquivo 65001 UTF-8, delimitador ponto e vírgula, localidade Português (Brasil)).
3. Relações 1:N, filtro em direção única:
   - `dEmpresas[ID_Empresa]` → `dContratos[ID_Empresa]`
   - `dContratos[ID_Contrato]` → `fMedicoes`, `fCustos`, `fAditivos`
   - `dCalendario[Data]` → `fMedicoes[Competencia]` e `fCustos[Competencia]`
4. `Premissas.csv` vira a tabela `Premissas` (uma linha), sem relação.
5. Tabelas de apoio (Inserir dados):
   - **OrdemAging** (`Faixa_Aging`, `Ordem`): A vencer 1 · 1–30 dias 2 · 31–60 dias 3 · 61–90 dias 4 · +90 dias 5 · Aguardando atesto 6 · Recebido 7. Relacione com `fMedicoes[Faixa_Aging]` ou use "Classificar por coluna".
   - **LinhasDRE** (`Ordem`, `Linha`): Receita bruta, (−) Deduções, Receita líquida, (−) Custos diretos, Lucro bruto, (−) Despesas admin, Resultado.
   - **TiposRetencao** (`Ordem`, `Tipo`): Tributos federais / IR, INSS, ISS, Conta vinculada.
6. Classifique `dCalendario[Mes_Ano]` por `dCalendario[Data]`.

## Elementos comuns a todas as páginas

| Python | Power BI |
|---|---|
| Cabeçalho escuro com logo, título e pergunta | Retângulo com gradiente `#120F33` → `#24165C`, imagem do logo e caixas de texto |
| Abas (Visão geral, Contratos...) | Páginas do relatório + **Navegador de páginas** |
| Barra de filtros | Segmentações de dados sincronizadas (Exibir → Sincronizar segmentações) |
| Período | Segmentação "Entre" em `dCalendario[Data]` (ou lista de `Mes_Ano`) |
| Empresa, Órgão, Contrato, Gestor | Segmentação suspensa, seleção múltipla, com pesquisa |
| Esfera | Segmentação em **botões** (bloco) com `dContratos[Esfera]` |
| Mais filtros | Painel de filtros, ou grupo de segmentações mostrado por indicador |
| Chips "Filtros ativos" e "Limpar filtros" | Botão **Limpar todas as segmentações** + painel de filtros visível |
| Rodapé | Caixa de texto + imagem |

## Página 1 · Visão geral

| Pos. | Visual Python | Visual Power BI | Campos e medidas |
|---|---|---|---|
| ③ | KPI Faturado | Cartão (novo) | `[Receita Bruta]`; referência: `[Var Faturado Último Mês %]` |
| ③ | KPI Recebido | Cartão (novo) | `[Recebido]`; referência: `[% Recebido]`, `[Líquido a Receber]` |
| ③ | KPI Margem operacional | Cartão (novo) | `[Margem Operacional %]`; referência: `[Resultado Operacional]`; cor por regra (<10% / 10–20% / >20%) |
| ④ | KPI Atrasado | Cartão (novo) com barra de destaque | `[Atrasado]`; referência: `[Notas Atrasadas]`, `DIVIDE([Atrasado],[A Receber])` |
| ⑤ | Faturado x Recebido por mês | Gráfico de linhas e colunas agrupadas | Eixo `dCalendario[Mes_Ano]`; colunas `[Receita Bruta]` (roxo) e `[Recebido]` (verde-azulado); linha `[% Recebido Acumulado]` |
| ⑥ | Para onde vai o faturamento | Gráfico de cascata | Categoria: tabela auxiliar **Destino** (`Ordem`, `Etapa`: Valor medido · (−) Glosas · (−) Retenções na fonte · Recebido · A receber); valor `[Destino Valor]` (abaixo); Valor medido, Recebido e A receber como **total**, Glosas e Retenções como **redução**. A cascata nativa só tem 3 cores (aumento, redução, total): para uma cor por etapa (navy, rosa, cinza, verde, âmbar), monte com colunas empilhadas e uma série de base invisível. Rótulos de dados em valor curto; valores completos na dica de ferramenta |
| ⑦ | Faturamento por empresa | Gráfico de rosca | Legenda `dEmpresas[Empresa]` à direita; valores `[Receita Bruta]`; raio interno ≈ 62%; rótulos de detalhe "Percentual do total"; cor fixa por empresa (3 fatias). No centro: cartão `[Receita Bruta]` (fonte Sora, negrito) com a legenda "faturado", sobreposto ao meio da rosca, porque o visual nativo não tem texto central |
| ⑧ | Precisa de atenção | Tabela com filtro Top N | (a) `dContratos[Orgao_Contratante]`, `[Atrasado]`, `[Maior Atraso Dias]`, filtro Top 3 por `[Atrasado]`; (b) contratos com `Status_Contrato = "Vence em até 90 dias"` |

## Página 2 · Contratos

| Pos. | Visual Python | Visual Power BI | Campos e medidas |
|---|---|---|---|
| ③ | KPI Contratos ativos | Cartão (novo) | `[Contratos Ativos]`; referência: `SUM(dContratos[Valor_Global_Atualizado])` |
| ③ | KPI Saldo contratual | Cartão (novo) | `[Saldo Contratual]`; referência: `DIVIDE([Saldo Contratual], SUM(dContratos[Valor_Global_Atualizado]))` |
| ③ | KPI % executado médio | Cartão (novo) | `[% Executado Ponderado]` |
| ④ | KPI Vencem em até 90 dias | Cartão (novo), âmbar | `[Vencem em 90 dias]` |
| ⑤ | Ranking de contratos por faturamento | Gráfico de barras agrupadas, ordenado | Eixo `dContratos[ID_Contrato]`; valor `[Receita Bruta]`; **cor das barras: fx → Regras** em `[Margem Operacional %]` |
| ⑥ | Saldo x % executado | Gráfico de barras 100% empilhadas | Eixo `dContratos[ID_Contrato]`; valores `[Executado Contrato]` e `[Saldo Contratual]`; % executado à direita de cada barra, em negrito, tamanho 11 (rótulos de dados da série Executado) |
| ⑦ | Tabela de contratos | Tabela | `ID_Contrato`, `Numero_Contrato`, `Orgao_Contratante`, `ID_Empresa`, `Esfera`, `Fim_Vigencia`, `Valor_Global_Atualizado`, `[Receita Bruta]` ("Fat. período": acompanha o filtro de período), `Saldo_Contratual`, `Perc_Executado` (**barras de dados**), `[Margem Operacional %]` (**ícones** por regra), `Status_Contrato` (**ícones**) |
| ⑧ | Linha do tempo de vencimentos | Tabela, Top 6 | `ID_Contrato`, `Orgao_Contratante`, `Fim_Vigencia`, `Dias_Para_Fim_Vigencia`; filtro `Dias_Para_Fim_Vigencia >= 0`; Top 6 pelo menor valor de `Dias_Para_Fim_Vigencia` |

## Página 3 · Recebimentos

| Pos. | Visual Python | Visual Power BI | Campos e medidas |
|---|---|---|---|
| ③ | KPI A receber | Cartão (novo) | `[A Receber]`; referência: `DIVIDE([A Receber],[Líquido a Receber])`, `[Notas em Aberto]` |
| ③ | KPI Prazo médio de recebimento | Cartão (novo) | `[Prazo Médio Receb.]` |
| ③ | KPI Aguardando atesto | Cartão (novo) | `[Aguardando Atesto]` (líquido, mesma base do aging); referência: nº de notas |
| ④ | KPI Atrasado | Cartão (novo), vermelho-rosado | `[Atrasado]`; referência: `[Notas Atrasadas]`, `[Maior Atraso Dias]` |
| ⑤ | Aging do valor em aberto | Gráfico de colunas agrupadas | Eixo `fMedicoes[Faixa_Aging]` (ordenado por OrdemAging, sem "Recebido"); valor `[A Receber]`; cores fixas por faixa |
| ⑥ | Prazo médio por esfera | Gráfico de colunas agrupadas + **linha constante** (painel Análise) | Eixo `dContratos[Esfera]`; valor `[Prazo Médio Receb.]`; linha constante = 14 (10 dias úteis), com o rótulo à esquerda para não cobrir as barras; cor por regra: âmbar acima do prazo contratual, verde dentro dele |
| ⑦ | Em aberto por órgão | **Matriz** | Linhas `dContratos[Orgao_Contratante]`; colunas `fMedicoes[Faixa_Aging]`; valor `[A Receber]`; **formatação condicional → cor da tela de fundo** (escala de cor) |
| ⑧ | Notas atrasadas | Tabela | `Numero_NF`, `ID_Contrato`, `Orgao_Contratante`, `Data_Vencimento`, `Dias_de_Atraso`, `Saldo_a_Receber`; filtro `Status_Recebimento = "Atrasado"`; ordenar por dias (desc.); todas as notas, com rolagem, na altura da matriz ao lado |

## Página 4 · DRE gerencial

| Pos. | Visual Python | Visual Power BI | Campos e medidas |
|---|---|---|---|
| ③ | KPI Receita bruta | Cartão (novo) | `[Receita Bruta]`; referência: `[Var Faturado Último Mês %]` |
| ③ | KPI Lucro bruto | Cartão (novo) | `[Lucro Bruto]`; referência: `[Margem Bruta %]` |
| ③ | KPI Resultado operacional | Cartão (novo) | `[Resultado Operacional]`; referência: `[Margem Operacional %]` |
| ④ | KPI Contratos com margem < 10% | Cartão (novo), vermelho-rosado se > 0 | `[Contratos Margem Baixa]` |
| ⑤ | Cascata da DRE | **Gráfico de cascata** | Categoria `LinhasDRE[Linha]` (ordenada por `Ordem`); valor `[Valor Linha DRE]`; cores: aumento/total roxo, redução rosa |
| ⑥ | Margem operacional por mês | Gráfico de linhas + **2 linhas constantes** (15% e 25%) | Eixo `dCalendario[Mes_Ano]`; valor `[Margem Operacional %]` |
| ⑦ | DRE por contrato | **Matriz** | Linhas `dContratos[ID_Contrato]`; valores `[Receita Bruta]`, `[Deduções]`, `[Receita Líquida]`, `[Custos Diretos]`, `[Lucro Bruto]`, `[Despesas Admin]`, `[Resultado Operacional]`, `[Margem Operacional %]` (ícones/cor por regra); subtotal = total do grupo |
| ⑧ | Composição dos custos | Gráfico de barras 100% empilhadas | Eixo `dEmpresas[ID_Empresa]`; valores `SUM(Custo_Pessoal)`, `SUM(Encargos_Trabalhistas)`, `SUM(Custos_Operacionais)`, `SUM(Subcontratacao)` |
| ⑧b | Resultado por empresa (abaixo da composição) | Tabela | `dEmpresas[ID_Empresa]`, `[Resultado Operacional]`, `[Margem Operacional %]` com ícone pela faixa de margem |

## Página 5 · Glosas e retenções

| Pos. | Visual Python | Visual Power BI | Campos e medidas |
|---|---|---|---|
| ③ | KPI Glosas | Cartão (novo) | `[Glosas]`; referência: `[% Glosa]` |
| ③ | KPI Retenções | Cartão (novo) | `[Retenções]`; referência: `DIVIDE([Retenções],[Receita Bruta])` |
| ③ | KPI Conta vinculada | Cartão (novo) | `[Conta Vinculada]`; referência: `DIVIDE([Conta Vinculada],[Retenções])` |
| ④ | KPI Contrato com maior glosa | Cartão (novo) | `[Contrato Maior Glosa]` (texto) + `[Maior Glosa]` |
| ⑤ | Glosas por mês | Gráfico de linhas e colunas agrupadas | Eixo `dCalendario[Mes_Ano]`; colunas `[Glosas]`; linha `[% Glosa]` |
| ⑥ | Retenções por tipo | Gráfico de barras agrupadas | Eixo `TiposRetencao[Tipo]`; valor `[Retenção por Tipo]` |
| ⑦ | Glosas por contrato | Gráfico de barras agrupadas, ordenado | Eixo `dContratos[ID_Contrato]`; valor `[Glosas]`; filtro do visual `[Glosas] > 0` |
| ⑧ | Retenções por esfera | Tabela com total | `dContratos[Esfera]`, `[Receita Bruta]`, `[Retenções]`, `DIVIDE([Retenções],[Receita Bruta])` |
| ⑧b | Retenções por mês (abaixo da tabela por esfera) | Gráfico de colunas agrupadas | Eixo `dCalendario[Mes_Ano]`; valores `[Retenções]`; cor neutra `#9C98B8` |

## Medidas extras (além das de `05_POWER_BI.md`)

**Filtro de status de recebimento e a DRE.** O status (recebido, atrasado...) filtra as notas, mas não muda o resultado do contrato.
No painel, a DRE, as margens e o "Fat. período" da tabela de contratos ignoram esse filtro. No Power BI, faça o mesmo nas medidas
de receita usadas na DRE, por exemplo:
`Receita Bruta DRE = CALCULATE ( [Receita Bruta], REMOVEFILTERS ( fMedicoes[Status_Recebimento] ) )`,
e use `[Receita Bruta DRE]` em Deduções, Receita Líquida, Lucro Bruto, Resultado e Margens.
Na página DRE, o subtítulo da cascata avisa quando o filtro de status está ativo.

```DAX
% Recebido Acumulado =
-- acumula do primeiro mês selecionado na segmentação até o mês do eixo
VAR _fim = MAX ( dCalendario[Data] )
VAR _periodo = FILTER ( ALLSELECTED ( dCalendario ), dCalendario[Data] <= _fim )
RETURN
    DIVIDE (
        CALCULATE ( [Recebido], _periodo ),
        CALCULATE ( [Líquido a Receber], _periodo )
    )

Var Faturado Último Mês % =
VAR _ult = CALCULATE ( MAX ( fMedicoes[Competencia] ) )
VAR _atual = CALCULATE ( [Receita Bruta], fMedicoes[Competencia] = _ult )
VAR _ant = CALCULATE ( [Receita Bruta], fMedicoes[Competencia] = EDATE ( _ult, -1 ) )
RETURN DIVIDE ( _atual - _ant, _ant )

Notas Atrasadas      = CALCULATE ( COUNTROWS ( fMedicoes ), fMedicoes[Status_Recebimento] = "Atrasado" )
Notas em Aberto      = CALCULATE ( COUNTROWS ( fMedicoes ), fMedicoes[Status_Recebimento] <> "Recebido" )
Maior Atraso Dias    = MAX ( fMedicoes[Dias_de_Atraso] )
Aguardando Atesto    = CALCULATE ( [A Receber], fMedicoes[Status_Recebimento] = "Aguardando atesto" )  -- líquido, igual à coluna do aging
Conta Vinculada      = SUM ( fMedicoes[Ret_Conta_Vinculada] )
Destino Valor        =  -- cascata "Para onde vai o faturamento" (tabela auxiliar Destino)
    SWITCH ( SELECTEDVALUE ( Destino[Etapa] ),
        "Valor medido", [Valor Medido],
        "(−) Glosas", - [Glosas],
        "(−) Retenções na fonte", - [Retenções],
        "Recebido", [Recebido],
        "A receber", [A Receber] )
% do Faturado        = DIVIDE ( [Receita Bruta], CALCULATE ( [Receita Bruta], ALLSELECTED ( dEmpresas ) ) )

Contratos Ativos     = CALCULATE ( COUNTROWS ( dContratos ), dContratos[Status_Contrato] <> "Encerrado" )
% Executado Ponderado =
    DIVIDE ( SUM ( dContratos[Faturado_Ate_2025] ) + SUM ( dContratos[Faturado_2026] ),
             SUM ( dContratos[Valor_Global_Atualizado] ) )
Executado Contrato   = SUM ( dContratos[Faturado_Ate_2025] ) + SUM ( dContratos[Faturado_2026] )

Contratos Margem Baixa =
    COUNTROWS ( FILTER ( VALUES ( dContratos[ID_Contrato] ),
                         [Receita Bruta] <> 0 && [Margem Operacional %] < 0.10 ) )

Valor Linha DRE =
SWITCH ( SELECTEDVALUE ( LinhasDRE[Linha] ),
    "Receita bruta",      [Receita Bruta],
    "(−) Deduções",       - [Deduções],
    "Receita líquida",    [Receita Líquida],
    "(−) Custos diretos", - [Custos Diretos],
    "Lucro bruto",        [Lucro Bruto],
    "(−) Despesas admin", - [Despesas Admin],
    "Resultado",          [Resultado Operacional] )
-- No visual de cascata, marque Receita líquida, Lucro bruto e Resultado como total
-- (ou use a cascata só com as linhas de valor e deixe o Power BI calcular o total final).

Retenção por Tipo =
SWITCH ( SELECTEDVALUE ( TiposRetencao[Tipo] ),
    "Tributos federais / IR", SUM ( fMedicoes[Ret_Tributos_Federais] ),
    "INSS",                   SUM ( fMedicoes[Ret_INSS] ),
    "ISS",                    SUM ( fMedicoes[Ret_ISS] ),
    "Conta vinculada",        SUM ( fMedicoes[Ret_Conta_Vinculada] ) )

Maior Glosa          = MAXX ( VALUES ( dContratos[ID_Contrato] ), [Glosas] )
Contrato Maior Glosa =
    MAXX ( TOPN ( 1, VALUES ( dContratos[ID_Contrato] ), [Glosas], DESC ), dContratos[ID_Contrato] )
```

## Cores (formatação condicional)

| Uso | Cor |
|---|---|
| Faturado / Receita / subtotais | `#4F3EF7` |
| Recebido / positivo | `#14A38B` |
| A vencer / atenção | `#F2A93B` |
| Atrasado / glosa / negativo | `#E0447C` |
| Aguardando atesto / retenções / neutro | `#9C98B8` |
| Aging | A vencer `#F7DA9B` · 1–30 `#F2A93B` · 31–60 `#E8784F` · 61–90 `#E0447C` · +90 `#A8235A` |
| Margem | < 10% `#E0447C` · 10–20% `#F2A93B` · > 20% `#14A38B` |
| Empresas | EMP01 `#4F3EF7` · EMP02 `#A08CFF` · EMP03 `#D92484` |
| Composição de custos | Pessoal `#17123D` · Encargos `#5F5B78` · Operacionais `#9C98B8` · Subcontratação `#CFCBE3` |

Sugestão: salve essas cores num **tema JSON** do Power BI (Exibir → Temas → Personalizar) com fontes Sora (títulos) e Inter (texto).
