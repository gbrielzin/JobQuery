# Artigos técnicos do JobQuery — "engineering blog como pesquisa"

Modelo copiado dos times de engenharia (Nubank, Itaú Tech, Mercado Livre): em vez de
só postar "fiz um projeto", publica-se a **decisão técnica como pesquisa** — o problema,
a investigação com número, a decisão, o trade-off e o aprendizado.

## Por que isso existe (posicionamento: desenvolvimento + dados)
O Gabriel se posiciona em **desenvolvimento e dados**, mirando banco (prioridade: **Itaú**).
Esses artigos são a prova de repertório: mostram que ele **decide com dado e comunica**,
não que ele "sabe uma ferramenta". Um ativo, três usos: currículo + conteúdo (LinkedIn) + entrevista.

## Regras (pesquisador — herdadas do CLAUDE.md)
- **Número com fonte e data** (D10). Nada de métrica inventada.
- Separar **fato, suposição e opinião** (D9).
- Registrar o **erro/becco também** (D6) — o post fica honesto e humano.
- **Rascunho ≠ publicado.** Nada vai pro LinkedIn sem o "manda" do Gabriel (F5).

## Formato de cada artigo
1. Gancho (a dor real) · 2. O problema técnico · 3. A investigação (medição) ·
4. A decisão + trade-off · 5. A arquitetura · 6. Próximo capítulo · 7. Aprendizado.

## Cadência
Um artigo por marco real do JobQuery v2 (coleta → warehouse → MCP próprio → Power BI).
Cada PR mergeado pode virar um (ver skill `/conteudo`).

## Fila
- [x] **01 —** Radar de vagas ético: por que MCP e não burlar o LinkedIn (`2026-12-24_radar-etico-mcp.md`) — *rascunho*
- [x] **02 —** MCP de dado público: câmbio/IPCA/Selic do BCB sem tocar em PII (`2026-12-24_mcp-dado-publico-bcb.md`) — *rascunho*
- [x] **03 —** DuckDB antes×depois: 6× no ranking — e a pegadinha do acento que quase virou número errado (`2026-12-25_duckdb-olap-antes-depois.md`) — *rascunho* (atualizado 26/12: correção aplicada, resultado idêntico)
- [x] **04 —** IA × regex na extração de skills: por que um LLM acha o que a lista de 28 termos nunca vê (`2026-12-26_ia-vs-regex-extracao-skills.md`) — *rascunho*
- [ ] 05 — Construindo meu próprio MCP sobre o warehouse (aprofundar `mcp_mercado.py`)
- [ ] 06 — O ranking de linguagens que o mercado realmente pede (saída ouro)
- [ ] 07 — Multi-fonte sem inflar: dedup cross-source (quando entrar a 2ª fonte BR)
