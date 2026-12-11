# 01 · Briefing

## Cliente
Grupo de 3 empresas de tecnologia que presta serviços a órgãos públicos federais, estaduais e municipais.
São 21 contratos, hoje controlados em planilhas soltas. O grupo usa ferramentas Microsoft.

## Problema
- Não há visão consolidada de quanto foi faturado, quanto entrou no caixa e quanto está em atraso.
- Glosas e retenções reduzem o caixa sem que ninguém enxergue o total.
- Falta alerta de contratos perto do fim da vigência ou com saldo acabando.
- A margem de cada contrato só aparece quando alguém monta a DRE à mão.

## Público
- **Diretoria:** quer bater o olho e saber se está tudo bem. Usa as páginas Visão geral e DRE.
- **Financeiro:** cobra os órgãos. Usa as páginas Recebimentos e Glosas e retenções.
- **Gestores de contrato:** acompanham os próprios contratos. Usam a página Contratos, filtrando por gestor.

## Princípios de design (obrigatórios)
1. **Entendimento em 5 segundos.** Cada página responde a uma pergunta, escrita no subtítulo da página.
2. **Leitura em Z.** O olho começa no canto superior esquerdo, corre para a direita, desce na diagonal e termina no canto inferior direito. O mais importante fica no topo à esquerda, e a ação ("o que precisa de atenção") fica no fim do Z, embaixo à direita. Detalhes em `03_LAYOUT_Z.md`.
3. **Pouco por página:** no máximo 4 KPIs e 4 visuais além da tabela.
4. **Cor com significado:** roxo = faturado/receita, verde-azulado = recebido, âmbar = a vencer/atenção, vermelho-rosado = atrasado/glosa. Nunca usar cor só para enfeitar.
5. **Todo número com contexto:** os KPIs mostram uma comparação (vs. mês anterior, % do total ou meta).
6. **Títulos que dizem a conclusão quando possível**, por exemplo "Recebido x Faturado por mês" em vez de "Gráfico 1".
7. **Filtros sempre visíveis e iguais em todas as páginas**, com indicação de filtro ativo e um botão "Limpar filtros".
8. **Reprodutível no Power BI:** só visuais nativos do Power BI (ver `05_POWER_BI.md`).

## Fora do escopo agora
Login, hospedagem, atualização automática e envio de e-mail. Vamos fazer depois. Deixe o código preparado: a fonte de dados é configurável em `dados.py`.
