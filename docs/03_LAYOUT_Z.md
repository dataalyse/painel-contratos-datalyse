# 03 · Layout em Z

## Como aplicar o Z em toda página
```
 ①  CABEÇALHO: logo + título da página ───────────────► ② data-base + filtros ativos
 ③  KPI principal ──► KPI ──► KPI ──────────────────────► ④ KPI de alerta
                                         ╲
                                           ╲  (diagonal)
 ⑤  Gráfico principal (largo, ~60%) ─────────────► ⑥ Gráfico de apoio (~40%)
 ⑦  Tabela de detalhe ───────────────────────────► ⑧ "Precisa de atenção" (fim do Z)
```
- **Topo esquerdo (③):** o número mais importante da página, com o maior destaque.
- **Topo direito (④):** o KPI de alerta (atrasado, vencendo, margem baixa), com cor de atenção.
- **Meio:** o "como chegamos aqui" (tendência, composição).
- **Fim do Z (⑧):** uma lista curta, de no máximo 5 linhas, do que exige ação. Quem só olhar o começo e o fim do Z já sabe o essencial.
- Grade de 12 colunas. Página pensada para 1366×768 sem rolagem até o fim da linha ⑥. Abaixo de 900 px de largura, empilhar na ordem ①→⑧.

## Barra de filtros (fixa, igual em todas as páginas)
Faixa horizontal logo abaixo do cabeçalho, no estilo dos slicers do Power BI:

| Filtro | Tipo | Padrão |
|---|---|---|
| Período (competência) | intervalo de meses | jan–nov/2026 |
| Empresa | múltipla escolha | todas |
| Esfera | botões: Federal / Estadual / Municipal | todas |
| Órgão contratante | múltipla escolha com busca | todos |
| Contrato | múltipla escolha com busca (mostra "Nº – Órgão") | todos |
| Gestor interno | múltipla escolha | todos |

- Em "Mais filtros" (expansível): Status de recebimento, Modalidade e Cessão de mão de obra (Sim/Não).
- Os filtros ficam em `st.session_state` e são mantidos ao trocar de página.
- Mostrar chips "Filtros ativos: Federal · EMP01 ✕" e um botão **Limpar filtros**.
- Filtros de dimensão (empresa, esfera, órgão etc.) se aplicam a dContratos e propagam para as tabelas fato pelo `ID_Contrato`. O período se aplica a `Competencia`.
- Navegação: abas no topo (`st.tabs` ou menu horizontal) com as 5 páginas abaixo.

---

## Página 1 · Visão geral
**Pergunta:** "Quanto faturamos, quanto entrou e quanto falta receber?"
| Pos. | Visual | Detalhe |
|---|---|---|
| ③ | KPI **Faturado** | Grande. Embaixo: variação do último mês vs. o anterior |
| ③ | KPI **Recebido** | % Recebido sobre o líquido |
| ③ | KPI **Margem operacional** | % e valor do resultado |
| ④ | KPI **Atrasado** | Valor em vermelho-rosado + "em X notas" |
| ⑤ | **Faturado x Recebido por mês** | Colunas agrupadas (Faturado roxo, Recebido verde-azulado) + linha de % recebido acumulado no eixo secundário |
| ⑥ | **Para onde vai o faturamento** | Cascata vertical: Valor medido → (−) Glosas → (−) Retenções na fonte → Recebido e A receber lado a lado (alterado de barra 100%, 16/12/2026) |
| ⑦ | **Faturamento por empresa** | Rosca com o faturado total no centro; legenda à direita com valor e % do total (barras → pizza em 11/12/2026, pizza → rosca em 16/12/2026) |
| ⑧ | **Precisa de atenção** | Até 5 itens: maiores atrasos (órgão, valor, dias) e contratos vencendo em até 90 dias |

## Página 2 · Contratos
**Pergunta:** "Como está cada contrato e quais precisam de renovação?"
| Pos. | Visual | Detalhe |
|---|---|---|
| ③ | KPI **Contratos ativos** | Número + valor global atualizado |
| ③ | KPI **Saldo contratual** | Quanto ainda pode ser faturado |
| ③ | KPI **% executado médio** | Ponderado pelo valor global |
| ④ | KPI **Vencem em até 90 dias** | Quantidade, em âmbar |
| ⑤ | **Ranking de contratos por faturamento** | Barras horizontais ordenadas, cor pela margem operacional (escala divergente) |
| ⑥ | **Saldo x % executado** | Barras de progresso (barra 100%: executado x saldo) por contrato |
| ⑦ | **Tabela de contratos** | Nº, órgão, empresa, esfera, fim da vigência, valor global, faturado 2026, saldo, % executado (barra no fundo da célula), margem operacional e status (ícone colorido) |
| ⑧ | **Linha do tempo de vencimentos** | Lista dos próximos fins de vigência, em ordem de data, com dias restantes |

## Página 3 · Recebimentos
**Pergunta:** "Quem está devendo, quanto e há quanto tempo?"
| Pos. | Visual | Detalhe |
|---|---|---|
| ③ | KPI **A receber** | Total em aberto |
| ③ | KPI **Prazo médio de recebimento** | Dias, da emissão da NF ao crédito |
| ③ | KPI **Aguardando atesto** | Valor faturado sem atesto do órgão |
| ④ | KPI **Atrasado** | Valor + nº de notas + maior atraso em dias |
| ⑤ | **Aging do valor em aberto** | Colunas por faixa: A vencer, 1–30, 31–60, 61–90, +90 dias e Aguardando atesto, em escala do âmbar ao vermelho |
| ⑥ | **Prazo médio por esfera** | Barras com linha de referência no prazo contratual |
| ⑦ | **Em aberto por órgão** | Matriz: órgão × faixa de aging, com valores e mapa de calor |
| ⑧ | **Notas atrasadas** | Tabela: NF, contrato, órgão, vencimento, dias de atraso e valor, ordenada por dias |

## Página 4 · DRE gerencial
**Pergunta:** "Quanto sobra, de fato, em cada contrato?"
| Pos. | Visual | Detalhe |
|---|---|---|
| ③ | KPI **Receita bruta** | |
| ③ | KPI **Lucro bruto** | + margem bruta % |
| ③ | KPI **Resultado operacional** | + margem operacional % |
| ④ | KPI **Contratos com margem < 10%** | Quantidade, em vermelho-rosado se > 0 |
| ⑤ | **Cascata da DRE** | Receita bruta → (−) Deduções → Receita líquida → (−) Custos diretos → Lucro bruto → (−) Despesas admin → Resultado. Subtotais em roxo e quedas em rosa |
| ⑥ | **Margem operacional por mês** | Linha com faixa-meta de 15% a 25% |
| ⑦ | **DRE por contrato** | Matriz com as linhas da DRE em colunas, um contrato por linha, total do grupo no fim e margem com formatação condicional |
| ⑧ | **Composição dos custos** | Barra empilhada: pessoal, encargos, operacionais e subcontratação |

## Página 5 · Glosas e retenções
**Pergunta:** "Quanto dinheiro fica pelo caminho antes de entrar no caixa?"
| Pos. | Visual | Detalhe |
|---|---|---|
| ③ | KPI **Glosas** | Valor + % sobre o medido |
| ③ | KPI **Retenções** | Valor + % sobre o faturado |
| ③ | KPI **Conta vinculada** | Valor retido em conta bloqueada |
| ④ | KPI **Contrato com maior glosa** | Nome + valor |
| ⑤ | **Glosas por mês** | Colunas, com linha de % glosa |
| ⑥ | **Retenções por tipo** | Barras: tributos federais/IR, INSS, ISS e conta vinculada |
| ⑦ | **Glosas por contrato** | Barras horizontais ordenadas |
| ⑧ | **Retenções por esfera** | Tabela curta: esfera, faturado, retido e % |

## Rodapé (todas as páginas)
"Datalyse · Dados fictícios para demonstração · Data-base 30/11/2026" à esquerda e símbolo da Datalyse à direita.
