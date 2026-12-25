# Benchmarks — métricas de melhoria (estilo Uber)

> Não basta **adotar** uma skill, ferramenta ou decisão técnica — mede-se o **ganho**, antes × depois.
> Empresas de engenharia (Uber e cia.) não só usam suas skills/agentes: elas **benchmarkam** o quanto cada
> uma melhora. Regra desta casa: número **medido**, com como mediu e data (D10); o que ainda não foi medido
> fica como **"a medir"** (D6) — nunca chutado.

## Método (como benchmarkar uma skill/workflow)
1. **Linha de base (D3):** medir o jeito antigo, ou o estado de antes.
2. **Mudar uma coisa só (D4):** aplicar a skill/decisão.
3. **Medir de novo**, na mesma condição. Registrar *antes × depois · como mediu · data*.
4. Cada benchmark honesto já é matéria-prima de um artigo ("medi que X melhora Y").

## Benchmarks medidos
| O que | Antes | Depois | Ganho | Como mediu | Data |
|---|---|---|---|---|---|
| Ranking de skills — motor da query (DuckDB × SQLite+regex), base inteira | 23.557 ms | 4.615 ms | **−80% / ≈5×** (conferência `IGUAIS` após correção) | `radar/bench_ranking_duckdb.py`, 69.363 vagas, mediana de 5 | 26/12 |
| Correção da divergência DuckDB (acento) — Excel inflado → correto | 397 (errado) | 186 (= SQLite) | **0 divergência**, 1 linha (`strip_accents`) | mesmo bench, conferência D4/D8 | 26/12 |
| Deduplicação do radar | 13.174 vagas | 1.264 únicas | **−90%**, 0 erro em 1.150 pág. | tabelas `rodadas`/`vagas` | 17/12 |
| Extração de skills — LLM × regex (prova-de-conceito, amostra 20 vagas tech) | 28 termos fixos | skill em alta em **8/12** vagas tech | pega n8n, IA, Flutter, MySQL, "Pyton"(typo) que o regex não vê | `docs/artigos/2026-12-26_ia-vs-regex-extracao-skills.md` | 26/12 |

## A medir (sem número honesto ainda — não chutar)
- **Extração LLM em produção:** rodar o LLM na base inteira (não só amostra) pra medir cobertura/precisão com gold set. Custo estimado: ~US$ 0,60 (fatia tech) a ~US$ 14 (base inteira, Haiku 5.5). Precisa de API + ok de custo.
- **`/pr` (workflow de PR):** tempo pra abrir um PR na mão × com a skill. → cronometrar o próximo.
- **`/conteudo`:** tempo pra transformar um PR em post × escrevendo do zero.
- **Coletor via MCP × raspagem:** além de ético, medir **estabilidade** (erros / 1.000 req). A Himalayas já deu meio dado: varredura sustentada → throttle.
- **n8n + Gemini (triagem de e-mail):** 55 e-mails classificados; minutos poupados = ainda medindo.

> Modelo: esta camada vale pros outros projetos. Benchmark de **decisão técnica** (DuckDB) e de **workflow/skill**
> (os de cima) seguem o mesmo método: antes × depois, medido.
