# Diário de engenharia — JobQuery

> **Captura CRUA do dia a dia.** 3 linhas por entrada: *o que mudou · o número · a decisão/trade-off/bug*.
> Não precisa ser bonito — precisa não perder o fato. Toda sexta (revisão D13), as melhores entradas
> viram artigo em `artigos/`. Número sempre medido, com antes/depois, comando e data (D10).
>
> É a base da esteira: **capturar aqui (diário) → lapidar no artigo (semanal) → publicar (com o "manda", F5).**

---

## 2026-12-25
- **DuckDB antes×depois medido** (eixo 6.2 do roadmap). Ranking de skills: SQLite+regex-no-Python vs DuckDB. **Base inteira (69.363 vagas): 24 s → 3,8 s (6,3×); fatia tech: 1,2 s → 374 ms (3,2×).** Bug/virada: o DuckDB (RE2) casou "excel" dentro de "excelência" (acento multi-byte vira fronteira falsa) → 397 vs 186; o SQLite é o correto. **Lição:** trocar de motor cobra custo de correção, re-medir com resultado idêntico antes de migrar. → virou `artigos/2026-12-25_duckdb-olap-antes-depois.md` + bench reprodutível `radar/bench_ranking_duckdb.py`.

## 2026-12-24
- **2ª fonte viva no warehouse (Himalayas).** Grava na mesma tabela `vagas`, `source='himalayas'`, chave `(id, source)`. **3.208 vagas** (total 69.363 com a Sólides). Decisão honesta: a API pública estrangula varredura em massa (bateu num teto ~página 162), então coletei **amostra de propósito** — não martelar endpoint de terceiro (D7/D15). Corrigi no caminho um bug de desempacotamento no `--selftest` e uma frase de viés de sobrevivente no docstring.
- **Roadmap de escala §6 no `arquitetura.md`.** 6 eixos de gargalo ao escalar (fontes/dedup, volume/DuckDB, consultas/rate-limit+cache, coleta no tempo, operação/alerta, observabilidade), cada um como *Fato → Hipótese → Em aberto → Como testar → Regra de decisão → Custo (FinOps)*, amarrado ao pilar Cost Optimization do AWS Well-Architected.
