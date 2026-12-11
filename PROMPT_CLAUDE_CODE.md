# Prompt para colar no Claude Code

Abra o Claude Code dentro da pasta `painel-contratos-datalyse` e cole o texto abaixo.

---

Você vai construir o **Painel de Contratos Públicos da Datalyse** em Python (Streamlit + Plotly).

Antes de escrever qualquer código:
1. Leia o `CLAUDE.md` e todos os arquivos de `docs/` (01 a 05).
2. Abra `data/Modelo_Contratos_Publicos_Datalyse.xlsx` e confira as abas e as colunas descritas em `docs/02_DADOS.md`.
3. Me mostre um plano curto, com a estrutura de pastas e a ordem das etapas, e siga sem esperar minha aprovação, a menos que encontre algo que contradiga os documentos.

Construa nesta ordem, validando cada etapa antes de seguir:

**Etapa 1 · Dados**
- `src/dados.py`: leitura do Excel, recálculo de todas as colunas derivadas conforme `02_DADOS.md` (atenção à regra de 10 dias úteis com `roll='backward'`), criação da dCalendario e a opção de exportar CSV (`python -m src.dados --exportar saida/`).
- `src/metricas.py`: uma função por medida, com os mesmos nomes das medidas DAX.
- `tests/test_metricas.py`: compare com TODOS os totais de validação. Rode `pytest` e só avance com tudo passando.

**Etapa 2 · Base visual**
- `.streamlit/config.toml` com o tema, `src/componentes.py` (CSS, cabeçalho com logo, card de KPI, formatadores pt-BR, rodapé) e `src/graficos.py` (funções Plotly padronizadas, com o comentário `# Power BI:` em cada uma).

**Etapa 3 · Filtros**
- `src/filtros.py`: barra horizontal de filtros mantida entre as páginas, chips de filtros ativos e o botão "Limpar filtros", conforme `03_LAYOUT_Z.md`.

**Etapa 4 · Páginas**
- As 5 páginas de `03_LAYOUT_Z.md`, sempre no padrão de leitura em Z (KPI principal no topo à esquerda, alerta no topo à direita, gráfico principal na diagonal e "Precisa de atenção" no fim do Z, embaixo à direita).
- Cada página com o subtítulo que diz a pergunta que ela responde.

**Etapa 5 · Revisão**
- Rode o app (`streamlit run app.py`) e confira cada página, testando combinações de filtros: um contrato só, só Municipal, um gestor, um período curto. Nenhum gráfico pode quebrar ou ficar vazio sem mensagem amigável ("Sem dados para os filtros selecionados").
- Confira que os totais da Visão geral sem filtros batem com os testes.
- Gere `README.md` (como instalar e rodar, em português) e `docs/MAPA_CONVERSAO.md` (visual por visual para o Power BI).

Critérios de pronto:
- Quem abrir o painel entende em 5 segundos se o grupo está bem: faturado, recebido, atrasado e margem.
- Visual limpo, com a identidade da Datalyse (`04_VISUAL.md`), números no formato brasileiro e cores com significado consistente.
- Todos os visuais com equivalente nativo no Power BI (`05_POWER_BI.md`).
- Testes passando.

Ao terminar, me diga em poucas linhas o que foi feito, como rodar e qualquer decisão que você tomou e que não estava nos documentos.
