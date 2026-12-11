# Painel de Contratos Públicos · Datalyse

Contexto permanente do projeto. Leia este arquivo e todos os arquivos de `docs/` antes de escrever código.

## O que é
Dashboard financeiro em Python para um grupo de 3 empresas de tecnologia que presta serviços ao governo (21 contratos).
Ele acompanha faturamento, recebimentos, saldo contratual, DRE gerencial, glosas e retenções.
Base de dados fictícia em `data/Modelo_Contratos_Publicos_Datalyse.xlsx`.

O cliente vai escolher entre manter o painel em Python ou migrar para Power BI.
Por isso, **todo visual precisa ter equivalente nativo no Power BI**, e os cálculos devem espelhar as medidas DAX de `docs/05_POWER_BI.md`.

## Documentos
| Arquivo | Conteúdo |
|---|---|
| `docs/01_BRIEFING.md` | Objetivo, público e princípios de design |
| `docs/02_DADOS.md` | Modelo de dados, regras de cálculo e totais de validação |
| `docs/03_LAYOUT_Z.md` | Layout página a página no padrão de leitura em Z, com filtros |
| `docs/04_VISUAL.md` | Identidade visual Datalyse, cores, fontes e formatos pt-BR |
| `docs/05_POWER_BI.md` | Equivalência de cada visual no Power BI e medidas DAX |

## Stack
- Python 3.11+, **Streamlit** (app) e **Plotly** (gráficos), pandas e openpyxl
- Sem banco de dados: lê o Excel, trata os dados e mantém tudo em memória com `st.cache_data`
- `requirements.txt` com versões fixadas

## Estrutura esperada
```
app.py                  # entrada do Streamlit (roteia as páginas)
src/
  dados.py              # leitura do Excel + recálculo das colunas derivadas
  metricas.py           # funções = medidas DAX (receita_bruta, recebido, ...)
  filtros.py            # barra de filtros e aplicação nos DataFrames
  graficos.py           # funções que devolvem figuras Plotly padronizadas
  componentes.py        # cards de KPI, cabeçalho, rodapé, CSS
  paginas/
    visao_geral.py  contratos.py  recebimentos.py  dre.py  glosas_retencoes.py
assets/                 # logos Datalyse
.streamlit/config.toml  # tema
tests/test_metricas.py  # confere os totais de docs/02_DADOS.md
```

## Regras
1. Textos da interface em português do Brasil, com formato brasileiro: `R$ 1.234.567,89`, `20,6%`, `30/11/2026`.
2. A camada de dados (`dados.py` + `metricas.py`) não importa Streamlit. Ela precisa poder exportar as tabelas tratadas para CSV, que depois servirão de fonte ao Power BI.
3. Recalcule as colunas derivadas em pandas a partir das colunas de entrada e da aba Premissas. Não confie nas fórmulas do Excel (o arquivo pode chegar sem valores em cache).
4. Os testes precisam bater com os totais de validação de `docs/02_DADOS.md`, com tolerância de R$ 0,05.
5. Não invente dados nem colunas. Se faltar algo, avise.
6. Nada de 3D, pizza com mais de 4 fatias, gráfico de radar, sankey ou sunburst, porque não têm equivalente simples no Power BI.
