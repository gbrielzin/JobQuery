# ADR-003 — Bronze em SQLite primeiro, warehouse analítico (DuckDB) depois

**Status:** Aceito (24/12/2026)

## Contexto
O projeto precisa de dois tipos de carga diferentes: (1) **escrita** durante a
coleta — muitos `INSERT OR REPLACE`, um de cada vez, resumível; e (2) **leitura
analítica** — varrer todas as linhas para rankear skills e montar retrato do
mercado. A tentação de engenheiro é já começar com a ferramenta "certa para
análise" (um DuckDB, um Parquet, um data lake). Mas na fase de coletar dado cru
o que importa é ter o bronze de pé rápido e sem fricção.

## Decisão
Começar o warehouse **bronze em SQLite** (`dados/bronze_solides.db`): embutido no
Python (`sqlite3`, zero instalação), 1 arquivo, transacional, perfeito para a
escrita incremental do coletor e para as consultas `SELECT` read-only dos MCP.
O **DuckDB** (warehouse colunar, bom para agregação analítica) fica para quando o
volume e a consulta analítica justificarem — citado como próximo passo nos
artigos, mas **ainda não implementado**. Princípio: **simplicidade antes de
otimizar** — não trazer ferramenta nova antes de a dor aparecer.

## Consequências / Trade-offs
- **Ganhou:** bronze pronto com zero dependência e zero infra (regra E4/E5 do
  CLAUDE.md); mesmo arquivo serve coleta e consulta; fácil de versionar a
  decisão, inspecionar e mover.
- **Abriu mão de:** performance analítica. Hoje `analise_mercado.py` e
  `ranking_skills` puxam **todas** as linhas e rodam regex em Python — custo
  O(n) por consulta, que num SQLite de 66k linhas ainda é barato, mas não escala
  tão bem quanto um motor colunar (DuckDB) faria uma agregação equivalente.
- **Em aberto:** a migração bronze (SQLite) → DuckDB está documentada como
  objetivo, não feita. O gatilho dessa migração (quantas vagas / que lentidão)
  é **a confirmar com o Gabriel** — hoje não há número de corte definido.
