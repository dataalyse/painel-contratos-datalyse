# 02 · Dados

Arquivo: `data/Modelo_Contratos_Publicos_Datalyse.xlsx`. A aba `Dicionário` descreve cada coluna. Ignore as abas `LEIA-ME`, `DRE_Contratos` (só conferência) e `Dicionário`.

## Modelo (estrela)
```
dEmpresas (ID_Empresa) 1──N dContratos (ID_Contrato) 1──N fMedicoes
                                                      1──N fCustos
                                                      1──N fAditivos
dCalendario (criar: 01/01/2026 a 31/12/2026, mensal) ── fMedicoes[Competencia], fCustos[Competencia]
```
- 3 empresas, 21 contratos, 228 medições e 228 linhas de custo (jan a nov/2026), 11 aditivos.
- `Competencia` é sempre o dia 1 do mês.

## Premissas (aba `Premissas`, coluna B)
Leia pelo rótulo da coluna A (não fixe o número da linha). Os nomes definidos no Excel estão entre parênteses.
| Premissa | Valor |
|---|---|
| Data-base (DataBase) | 30/11/2026 |
| Retenção federal total, IR+CSLL+COFINS+PIS (RetFed_Total) | 9,45% |
| Retenção de IR por estados e municípios (RetIR_EstMun) | 4,8% |
| INSS, só com cessão de mão de obra (RetINSS) | 11% |
| ISS, só órgãos municipais (RetISS) | 5% |
| Conta vinculada, só com cessão de mão de obra (RetContaVinc) | 12% |
| Deduções sobre a receita na DRE (AliqDeducoes) | 8,65% |

## Recálculo das colunas derivadas (pandas)
Leia apenas as colunas de entrada e recalcule o resto.

**dContratos**
- `Valor_Aditivos` = soma de `fAditivos.Valor_Impacto` por contrato
- `Valor_Global_Atualizado` = `Valor_Global_Original` + `Valor_Aditivos`
- `Faturado_2026` = soma de `fMedicoes.Valor_Faturado` por contrato
- `Saldo_Contratual` = `Valor_Global_Atualizado` − `Faturado_Ate_2025` − `Faturado_2026`
- `Perc_Executado` = (`Faturado_Ate_2025` + `Faturado_2026`) / `Valor_Global_Atualizado` (0 se o denominador for 0)
- `Dias_Para_Fim_Vigencia` = `Fim_Vigencia` − DataBase, em dias
- `Status_Contrato` = "Encerrado" se dias < 0; "Vence em até 90 dias" se dias ≤ 90; senão "Vigente"

**fMedicoes** (traga `Esfera` e `Cessao_Mao_de_Obra` de dContratos)
- `Valor_Faturado` = `Valor_Medido` − `Valor_Glosa`
- `Data_Vencimento`: se `Data_Atesto_Liquidacao` estiver vazia, fica vazia. Se `Prazo_Pagamento_Dias` = 10, use 10 dias úteis, igual ao `WORKDAY` do Excel: `np.busday_offset(data, 10, roll='backward')`. O `roll='backward'` é obrigatório para atestos em fim de semana. Senão, use atesto + prazo em dias corridos.
- `Ret_Tributos_Federais` = round(Faturado × (9,45% se Esfera = Federal, senão 4,8%), 2)
- `Ret_INSS` = round(Faturado × 11%, 2) se cessão = "Sim", senão 0
- `Ret_ISS` = round(Faturado × 5%, 2) se Esfera = Municipal, senão 0
- `Ret_Conta_Vinculada` = round(Faturado × 12%, 2) se cessão = "Sim", senão 0
- `Total_Retencoes` = soma das 4 retenções
- `Valor_Liquido_a_Receber` = Faturado − Total_Retencoes
- `Valor_Recebido` = Líquido se houver `Data_Recebimento`, senão 0
- `Saldo_a_Receber` = Líquido − Recebido
- `Status_Recebimento`: "Recebido" se houver data de recebimento; senão "Aguardando atesto" se não houver atesto; senão "Atrasado" se DataBase > vencimento; senão "A vencer"
- `Dias_de_Atraso` = DataBase − vencimento se Atrasado, senão 0
- `Faixa_Aging`: Recebido / Aguardando atesto / A vencer / 1–30 dias / 31–60 dias / 61–90 dias / +90 dias
- `Dias_Emissao_ao_Recebimento` = `Data_Recebimento` − `Data_Emissao_NF` (vazio se não recebido)

**fCustos**
- `Total_Custos_Diretos` = Pessoal + Encargos + Operacionais + Subcontratação

## Métricas (`metricas.py`, uma função por medida)
| Medida | Regra |
|---|---|
| Receita Bruta (Faturado) | soma de Valor_Faturado |
| Valor Medido | soma de Valor_Medido |
| Glosas | soma de Valor_Glosa |
| % Glosa | Glosas / Valor Medido |
| Retenções | soma de Total_Retencoes |
| Líquido a Receber | soma de Valor_Liquido_a_Receber |
| Recebido | soma de Valor_Recebido |
| A Receber | soma de Saldo_a_Receber |
| Atrasado | A Receber onde Status = Atrasado |
| % Recebido | Recebido / Líquido a Receber |
| Deduções | Receita Bruta × 8,65% |
| Receita Líquida | Receita Bruta − Deduções |
| Custos Diretos | soma de Total_Custos_Diretos |
| Lucro Bruto / Margem Bruta | Receita Líquida − Custos Diretos / ÷ Receita Bruta |
| Despesas Admin | soma de Despesas_Admin_Rateadas |
| Resultado Operacional / Margem Operacional | Lucro Bruto − Despesas Admin / ÷ Receita Bruta |
| Prazo Médio de Recebimento | média de Dias_Emissao_ao_Recebimento (só recebidos) |
| Saldo Contratual | soma de Saldo_Contratual (dContratos filtrado) |

## Totais de validação (sem filtros, jan a nov/2026)
Use estes valores em `tests/test_metricas.py`.
| Medida | Valor |
|---|---|
| Valor Medido | 40.842.614,59 |
| Glosas | 402.791,32 |
| Receita Bruta (Faturado) | 40.439.823,27 |
| Retenções | 7.474.040,17 |
| Líquido a Receber | 32.965.783,10 |
| Recebido | 24.642.178,60 |
| A Receber | 8.323.604,50 |
| Atrasado | 2.601.528,74 |
| Deduções | 3.498.044,71 |
| Receita Líquida | 36.941.778,56 |
| Custos Diretos | 26.072.806,70 |
| Lucro Bruto | 10.868.971,86 (Margem Bruta 26,9%) |
| Despesas Admin | 2.661.077,34 |
| Resultado Operacional | 8.207.894,52 (Margem Operacional 20,3%) |
| Prazo Médio de Recebimento | 58,5 dias |
| Status (nº de medições) | Recebido 167 · Aguardando atesto 29 · Atrasado 19 · A vencer 13 |
| Status dos contratos | Vigente 18 · Vence em até 90 dias 3 (CT09, CT16, CT18) |
| Aging das notas atrasadas (nº) | 1–30 dias 13 · 31–60 dias 4 · 61–90 dias 1 · +90 dias 1 (MD0095, CT09, 96 dias) |
| Contratos com resultado negativo | CT16 (−179.118,31, margem −15,0%) · CT07 (−19.635,56, margem −1,3%) |

### Ajustes na base para a apresentação (16/12/2026)
Feitos de propósito, para a demonstração ter um contrato no prejuízo e uma nota com mais de 90 dias de atraso:
- **CT16 (Autarquia Federal C):** `Subcontratacao` de jun a nov/2026 (CU0168 a CU0173) aumentou R$ 141.650,00 no total. O contrato passou a ter prejuízo de R$ 179 mil (margem operacional −15%), com lucro bruto também negativo.
- **MD0095 (CT09, competência jul/2026):** `Data_Atesto_Liquidacao` passou de 04/09/2026 para 12/08/2026. A nota vence em 26/08/2026 e fica com 96 dias de atraso (faixa +90 dias). O valor atrasado total não muda.

## Exportação para o Power BI
Crie `python -m src.dados --exportar saida/`, que grava `dEmpresas.csv`, `dContratos.csv`, `fMedicoes.csv`, `fCustos.csv`, `fAditivos.csv` e `dCalendario.csv` já tratados (UTF-8 com BOM, separador `;`, decimal `,`).
