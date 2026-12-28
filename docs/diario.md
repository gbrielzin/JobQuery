# Diário de engenharia — JobQuery

> **Captura CRUA do dia a dia.** 3 linhas por entrada: *o que mudou · o número · a decisão/trade-off/bug*.
> Não precisa ser bonito — precisa não perder o fato. Toda sexta (revisão D13), as melhores entradas
> viram artigo em `artigos/`. Número sempre medido, com antes/depois, comando e data (D10).
>
> É a base da esteira: **capturar aqui (diário) → lapidar no artigo (semanal) → publicar (com o "manda", F5).**

---

## 2026-12-28
- **Ataques contra a IA real:** 9 inventados, a IA obedeceu em 1 e o código barrou; 0 passaram. → ADR-007
- **DynamoDB** diz o que é novo mesmo com 2 coletores juntos: 50 novas e 50 iguais, 0 em dobro (local). → ADR-010
- **Rastro de ponta a ponta:** 20 de 20 vagas seguidas do Kotlin ao Java. Custo: 26 bibliotecas a mais. → ADR-011
- **3ª fonte na tabela única: Gupy, +2.559 vagas** (69.363 → 71.922). Repetição medida antes: 1 em 1.308 por título e empresa, abaixo do corte de 5% do §6.1, então chave simples. → ADR-009
- **Agente de vagas, com a especificação escrita antes.** 1ª lista real: 5 vagas, 0 serviam; faltava a regra de lugar e nível. Com ela, 5 de 5 no lugar e no nível. → ADR-009
- **IA × regra simples: a IA perdeu por enquanto** (1, 2 e 1 propostas aceitas contra 5). Erro meu no exemplo da instrução e um 503 que derrubava o agente, os dois corrigidos. Falta um gabarito para concluir. → ADR-009
- **Bibliotecas: 111 falhas conhecidas → 0** (57 graves → 0). Troca: Spring Boot 3.5.6 → 4.2.1. Custo: vazão mediana −19% em 6 × 100 mil eventos, causa não isolada. → ADR-006
- **Dois erros que nenhum teste via:** chave do JWT com valor padrão no código, que o gitleaks padrão deixou passar, e `/actuator/prometheus` prometido no README, mas dando 404. → ADR-006
- **Prompt injection reproduzido e corrigido** no leitor de e-mails: a resposta da IA podia trocar o identificador. 0 de 158 e-mails reais barrados por engano. → ADR-007
- **Terraform escrito e testado, sem deploy.** O alarme que faltava era o do silêncio: nada falha quando nada roda. → ADR-008

## 2026-12-26
- **Fechei o loop do DuckDB (achar→medir→corrigir→re-medir).** A divergência de ontem (Excel 397 vs 186) era o `\b` do RE2 ser fronteira ASCII — não existe flag Unicode pra `\b` no RE2. Corrigi pelo outro lado: `strip_accents()` no texto do lado DuckDB antes do regex (1 linha). **Re-medi exigindo igualdade: conferência `IGUAIS`** (Excel voltou pra 186 nos dois); base inteira **23.557 ms → 4.615 ms (≈5×)**, tech 1.274 → 418 ms (≈3×). Resultado: o ganho virou **adotável** — a migração do §6.2 saiu de "em aberto por correção" pra "em aberto só por custo de 1 motor a mais". → atualizei o case `artigos/2026-12-25_duckdb-olap-antes-depois.md` (seção Correção) e `benchmarks.md`.
- **Ciclo IA×regex na extração de skills (prova-de-conceito).** Amostra determinística de 20 vagas tech; regex de produção (28 termos) × LLM. Achados medidos: **40% da "área tecnologia" é ruído** (não-tech); nas 12 tech reais, **em 8 o LLM achou skill em alta que o regex não vê** (n8n, IA aplicada, Flutter, Android, Sankhya, MySQL, e um "Pyton" com typo). 3 motivos: vocabulário fixo (cego a emergente), fragilidade a variação (typo/variante), taxonomia só-dev. Trade-off honesto: desenho **híbrido** (regex core barato + LLM na cauda), não trocar tudo. Produtizar custa ~US$ 0,60 (tech) a ~US$ 14 (base) em Haiku — decisão + ok de custo do Gabriel. → case `artigos/2026-12-26_ia-vs-regex-extracao-skills.md`.

## 2026-12-25
- **DuckDB antes×depois medido** (eixo 6.2 do roadmap). Ranking de skills: SQLite+regex-no-Python vs DuckDB. **Base inteira (69.363 vagas): 24 s → 3,8 s (6,3×); fatia tech: 1,2 s → 374 ms (3,2×).** Bug/virada: o DuckDB (RE2) casou "excel" dentro de "excelência" (acento multi-byte vira fronteira falsa) → 397 vs 186; o SQLite é o correto. **Lição:** trocar de motor cobra custo de correção, re-medir com resultado idêntico antes de migrar. → virou `artigos/2026-12-25_duckdb-olap-antes-depois.md` + bench reprodutível `radar/bench_ranking_duckdb.py`.

## 2026-12-24
- **2ª fonte viva no warehouse (Himalayas).** Grava na mesma tabela `vagas`, `source='himalayas'`, chave `(id, source)`. **3.208 vagas** (total 69.363 com a Sólides). Decisão honesta: a API pública estrangula varredura em massa (bateu num teto ~página 162), então coletei **amostra de propósito** — não martelar endpoint de terceiro (D7/D15). Corrigi no caminho um bug de desempacotamento no `--selftest` e uma frase de viés de sobrevivente no docstring.
- **Roadmap de escala §6 no `arquitetura.md`.** 6 eixos de gargalo ao escalar (fontes/dedup, volume/DuckDB, consultas/rate-limit+cache, coleta no tempo, operação/alerta, observabilidade), cada um como *Fato → Hipótese → Em aberto → Como testar → Regra de decisão → Custo (FinOps)*, amarrado ao pilar Cost Optimization do AWS Well-Architected.
