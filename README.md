# Painel de Contratos Públicos · Datalyse

Dashboard financeiro dos 21 contratos públicos do grupo (3 empresas): faturamento, recebimentos, saldo contratual, DRE gerencial, glosas e retenções.
Feito em Python (Streamlit + Plotly), com todos os visuais pensados para ter equivalente nativo no Power BI.

> Base de dados fictícia, só para demonstração.

## Como instalar (Windows)

Pré-requisito: Python 3.11 ou mais novo ([python.org](https://www.python.org/downloads/)).

Abra o PowerShell **dentro desta pasta** e rode:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Como rodar

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

O painel abre em <http://localhost:8501>. Para abrir direto numa página, use `?pagina=`:
`visao-geral`, `contratos`, `recebimentos`, `dre` ou `glosas-retencoes` (ex.: <http://localhost:8501/?pagina=dre>).

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest
```

- `tests/test_metricas.py` confere todas as medidas com os totais de validação de `docs/02_DADOS.md` (tolerância de R$ 0,05).
- `tests/test_app.py` roda as 5 páginas com várias combinações de filtros (um contrato, só Municipal, um gestor, um mês, combinação vazia...) e garante que nada quebra.

## Exportar para o Power BI

```powershell
.\.venv\Scripts\python.exe -m src.dados --exportar saida/
```

Grava em `saida/` os arquivos `dEmpresas.csv`, `dContratos.csv`, `fMedicoes.csv`, `fCustos.csv`, `fAditivos.csv`, `dCalendario.csv` e `Premissas.csv`,
já tratados, em UTF-8 com BOM, separador `;`, decimal `,` e datas no formato `aaaa-mm-dd`.
O passo a passo da conversão, visual por visual, está em [`docs/MAPA_CONVERSAO.md`](docs/MAPA_CONVERSAO.md).

## Trocar a fonte de dados

Por padrão o painel lê `data/Modelo_Contratos_Publicos_Datalyse.xlsx`. Para usar outro arquivo com a mesma estrutura:

```powershell
$env:DATALYSE_EXCEL = "C:\caminho\para\outro_arquivo.xlsx"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

O painel usa só as colunas de entrada e recalcula todas as colunas derivadas (retenções, vencimentos, status, aging, saldo...) a partir delas e da aba `Premissas`.
Por isso funciona mesmo que o Excel chegue sem os valores das fórmulas.

## Identidade visual: apresentação x versão do cliente

Para a apresentação, o painel usa a **identidade da Datalyse** (cores, fontes e logo), e o rodapé avisa isso em todas as páginas.
Depois do fechamento, troque para a marca da empresa contratante. A troca é toda visual: dados, cálculos e testes não mudam.

### Trocar para a marca do cliente

| O quê | Onde |
|---|---|
| Cores principais (faturado, recebido, atenção, atrasado, neutro, rosa de destaque) | `src/componentes.py`, bloco "Cores" no topo do arquivo |
| Cores por empresa, aging e margem | `src/componentes.py`: `CORES_EMPRESA`, `CORES_AGING`, `CORES_MARGEM` |
| Cores da composição de custos | `src/graficos.py`: `CORES_CUSTOS` |
| Faixa do cabeçalho (`#120F33` → `#24165C`) e linha de 3 px (`#4F3EF7` → `#D92484`) | `src/componentes.py`, CSS `.dl-header` e `.dl-linha` |
| Fontes (Sora e Inter) | `src/componentes.py`, primeira linha do CSS (`@import` do Google Fonts) e regras `font-family` |
| Logos | substitua os arquivos em `assets/` mantendo os nomes, ou ajuste os nomes em `cabecalho()` e `rodape()` |
| Frase "DADOS · SISTEMAS · AUTOMAÇÃO" | `src/componentes.py`, função `cabecalho()` |
| Aviso de apresentação no rodapé | `src/componentes.py`, função `rodape()` (apague o trecho `dl-aviso-marca`) |
| Tema do Streamlit (cor primária, fundo, texto) | `.streamlit/config.toml` |
| Nome da aba do navegador | `app.py`, `page_title` |
| Power BI | tabela "Cores" de `docs/MAPA_CONVERSAO.md` → tema JSON |

Cuidados ao escolher as cores do cliente:
- **Mantenha o significado:** faturado, recebido, atenção, atrasado e neutro precisam continuar sendo cinco cores diferentes, usadas sempre para a mesma coisa.
- **Verde e vermelho:** recebido costuma seguir verde e atrasado vermelho, mesmo que a marca não tenha essas cores.
- **Cores parecidas:** confira se as cores de empresas vizinhas não ficam parecidas demais (veja abaixo).
- **Fundo dos cabeçalhos de tabela:** precisa ser escuro, para o texto branco ficar legível.

Para conferir se duas cores vizinhas são distinguíveis (inclusive por daltônicos), use um verificador de contraste.
Neste computador, o Node.js já está instalado para isso.

## Estrutura

```
app.py                  entrada do Streamlit: cabeçalho, abas, filtros e página
src/
  dados.py              leitura do Excel, recálculo das colunas, calendário e exportação CSV
  metricas.py           uma função por medida DAX (receita_bruta, recebido, atrasado, ...)
  filtros.py            barra de filtros, chips de filtros ativos e aplicação nas tabelas
  graficos.py           gráficos Plotly padronizados, cada um com o comentário "# Power BI:"
  componentes.py        cores, formatação pt-BR, CSS, cabeçalho, KPI, tabelas e rodapé
  paginas/              visao_geral, contratos, recebimentos, dre, glosas_retencoes
assets/                 logos Datalyse
.streamlit/config.toml  tema
tests/                  testes das medidas e das páginas
docs/                   briefing, dados, layout, identidade visual, Power BI e mapa de conversão
```

`dados.py` e `metricas.py` não dependem do Streamlit: podem ser usados em scripts, notebooks ou rotinas de atualização.
