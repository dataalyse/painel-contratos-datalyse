# 04 · Identidade visual

## Marca
- Logos em `assets/`: `datalyse_simbolo.png` (símbolo "D"), `datalyse_wordmark_escuro.png` (fundos claros) e `datalyse_wordmark_branco.png` (fundos escuros).
- Cabeçalho: faixa escura (gradiente `#120F33` → `#24165C`) com símbolo + wordmark branco à esquerda e, abaixo, "DADOS · SISTEMAS · AUTOMAÇÃO" em letras pequenas e espaçadas. Uma linha fina de 3 px com o gradiente da marca (`#4F3EF7` → `#D92484`) separa o cabeçalho do conteúdo.
- Corpo do painel em fundo claro.

## Tipografia
- Títulos e números dos KPIs: **Sora** (700/800), via Google Fonts.
- Textos, rótulos e tabelas: **Inter** (400/500/600).
- No Plotly: `font_family="Inter"`.

## Cores
| Uso | Cor |
|---|---|
| Texto principal / navy | `#17123D` |
| Texto secundário | `#5F5B78` |
| Bordas e grades | `#E4E1F5` |
| Fundo da página | `#F7F6FC` |
| Fundo dos cards | `#FFFFFF` |
| Roxo marca: Faturado / Receita / subtotais | `#4F3EF7` |
| Rosa marca: destaques e chips | `#D92484` |
| Recebido / positivo | `#14A38B` |
| A vencer / atenção | `#F2A93B` |
| Atrasado / glosa / negativo | `#E0447C` |
| Aguardando atesto / neutro | `#9C98B8` |

- **Aging (sequencial):** A vencer `#F7DA9B` → 1–30 `#F2A93B` → 31–60 `#E8784F` → 61–90 `#E0447C` → +90 `#A8235A`. Aguardando atesto `#9C98B8`.
- **Margem (divergente):** < 10% `#E0447C`, 10–20% `#F2A93B`, > 20% `#14A38B`.
- **Empresas (categórico):** EMP01 `#4F3EF7`, EMP02 `#A08CFF`, EMP03 `#D92484`.
- Ajuste de 11/12/2026: EMP02 (era `#8B6CFF`) e "A vencer" (era `#F2C46B`) foram clareados porque ficavam quase iguais à cor vizinha (teste de contraste e daltonismo).

> **Identidade para apresentação.** Esta é a identidade da Datalyse, usada na apresentação ao cliente.
> Depois do fechamento, o painel recebe as cores, as fontes e o logo da empresa contratante (ver "Trocar para a marca do cliente" no README).
- A mesma coisa tem sempre a mesma cor em todas as páginas.

## Componentes
- **Card de KPI:** fundo branco, borda 1 px `#E4E1F5`, raio 12 px, padding 16 px. Rótulo pequeno em maiúsculas espaçadas (`#5F5B78`), valor em Sora 800 de ~28 px e linha de contexto embaixo (seta ▲▼ colorida + texto). O KPI de alerta (④) tem uma borda esquerda de 4 px na cor de alerta.
- **Cards de gráfico:** mesmo estilo. Título em Inter 600 de 14 px e subtítulo de uma linha em cinza.
- **Plotly:** `template="plotly_white"`, sem título interno (o título vai no card), grades horizontais leves, sem grade vertical, legenda no topo à esquerda na horizontal, `displayModeBar=False`, hover em pt-BR com `R$`.
- **Tabelas:** cabeçalho navy com texto branco, linhas zebradas `#FAF9FF` e números alinhados à direita. Status como bolinha colorida + texto.
- **Barra de filtros:** fundo branco, chips com borda e o filtro ativo preenchido em roxo claro `#EEEBFF`.
- CSS customizado em `componentes.py` (injetado com `st.markdown(..., unsafe_allow_html=True)`). Esconder o menu e o rodapé padrão do Streamlit.

## Formatação pt-BR
- Moeda: `R$ 1.234.567,89`. Nos KPIs, use abreviação: `R$ 40,4 mi`, `R$ 812 mil`.
- Percentual: `20,6%`. Datas: `30/11/2026`. Meses: `jan/26`.
- Implemente os formatadores em `componentes.py` sem depender do locale do sistema.
