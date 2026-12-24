# Arquitetura do JobQuery (radar de mercado de vagas)

> Documento vivo. Descreve a arquitetura **real** do que já está no repositório
> (pasta `radar/`), não um plano. Onde algo ainda não existe, está marcado como
> **A FAZER** ou **a confirmar com o Gabriel** — sem inventar componente.
>
> **Data:** 24/12/2026 · **Base:** código em `radar/` + `radar/SECURITY.md` +
> rascunhos em `docs/artigos/`.
> Números de volume: medição própria sobre `radar/dados/bronze_solides.db`
> (24/12/2026): **66.155 vagas** coletadas (fonte única `solides`, retomado até a
> página 1394).

Este é um **C4 leve em texto** (modelo C4 = Context, Container, Component,
Code; aqui ficamos nos dois primeiros níveis, que é o que o projeto pede hoje).

---

## 1. Nível 1 — Contexto (quem fala com quem)

O JobQuery coleta o mercado de vagas brasileiro de **fontes com porta aberta
oficial**, guarda tudo cru num **warehouse bronze local (SQLite)** e reexpõe esse
dado por **dois MCP servers próprios**, que qualquer IA consulta em linguagem
natural. As saídas são consulta por IA, análise e observabilidade.

```
   FONTES (porta aberta)                WAREHOUSE                SERVIDORES MCP               SAÍDAS
   ─────────────────────                ─────────                 (próprios)                  ──────

  Sólides  ──MCP público──┐
  (mcp.solides.com.br,    │
   sem login, read-only)  │        ┌──────────────────┐     ┌────────────────────┐    ┌─────────────────────┐
                          ├──bruto─►│  bronze_solides  │◄────┤  mcp_mercado.py    │◄───┤ IA / Claude         │
  BCB SGS (API pública)   │        │  .db  (SQLite)   │ SEL │  "JobMarket BR"    │ NL │ (pergunta em texto) │
  IBGE Agregados v3 ──────┘        │  66.155 vagas    │ ECT │  4 tools read-only │    └─────────────────────┘
  (direto no 2º MCP,               │  tabela `vagas`  │     │  + camada de segur.│
   não entra no bronze)            └──────────────────┘     └─────────┬──────────┘    ┌─────────────────────┐
                                           ▲                          │ grava         │ analise_mercado.py  │
                                           │                          ▼               │ (ranking/retrato)   │
                                    coletar_solides.py        audit_log.jsonl ────────►│ observabilidade.py  │
                                    (coletor bronze,          (append-only)            │ (métricas do log)   │
                                     resumível/idempotente)                            └─────────────────────┘

  BCB / IBGE ──API pública──► mcp_dado_publico.py "DadoPublico BR" ──► IA (enriquece vaga com macro)
```

**Atores externos**
- **Sólides** — portal de vagas que abriu um **MCP público oficial**
  (`https://mcp.solides.com.br/ats/candidate`): sem login, só leitura. É a fonte
  do bronze. (Ver ADR-001.)
- **BCB (SGS)** e **IBGE (Agregados v3)** — APIs públicas de dado macro
  (câmbio PTAX, IPCA, Selic, renda por UF). Consumidas **ao vivo** pelo 2º MCP;
  **não** entram no warehouse bronze. (Ver ADR-005.)
- **Cliente IA** (Claude ou outro) — fala com os MCP servers por stdio local.

---

## 2. Nível 2 — Contêineres / módulos (o que cada arquivo faz)

Tudo roda local, por processo, **liga quando usa** (regra E4 do CLAUDE.md: nada
ligado 24h). Não há servidor de rede, container Docker nem serviço gerenciado
hoje.

| Módulo (`radar/`) | Papel | Entrada → Saída | Observações |
|---|---|---|---|
| `coletar_solides.py` | **Coletor bronze** do mercado | MCP Sólides → `dados/bronze_solides.db` | Resumível (`meta.last_page`), idempotente (`INSERT OR REPLACE` por `(id, source)`), reconecta sozinho, educado (pausa entre páginas). Ver ADR-002. |
| `dados/bronze_solides.db` | **Warehouse bronze** (SQLite) | — | Tabela `vagas` (16 campos crus + `descricao` + `source` + `collected_at`); tabela `meta` (checkpoint). 66.155 linhas. Ver ADR-003. |
| `mcp_mercado.py` | **MCP próprio nº 1** — "JobMarket BR" | SQLite `vagas` → 4 tools NL (`estatisticas`, `ranking_skills`, `amostra`, `contar`) | Read-only (só `SELECT`), stdio local. Camada de segurança: valida → rate-limit → executa → audita (decorator `seguro`). Ver ADR-004. |
| `mcp_dado_publico.py` | **MCP próprio nº 2** — "DadoPublico BR" | API BCB/IBGE ao vivo → 4 tools (`cotacao_dolar`, `inflacao_ipca`, `selic`, `renda_media_por_uf`) | Só stdlib (`urllib`), sem dependência nova. Toda resposta carrega `fonte` (atribuição). Ver ADR-005. |
| `dados/audit_log.jsonl` | **Trilha de auditoria** | escrito por `mcp_mercado.py` | 1 linha JSON por chamada (`ts`, `tool`, `args`, `status`, `detalhe`), append-only, gitignorada. |
| `observabilidade.py` | **Painel textual** sobre o motor | `audit_log.jsonl` → métricas | Total de chamadas, por tool, por status, taxa de erro, por dia. Mesmo papel que CloudWatch/Grafana fazem sobre log estruturado, sem instrumentar o código. |
| `analise_mercado.py` | **Análise ouro-ish** (ad hoc) | SQLite `vagas` → relatório no terminal | Ranking de linguagens/stack por regex, distribuição de modalidade/senioridade, top empresas, % com salário. Leitura direta do bronze (ainda não é camada ouro materializada). |

**Outros coletores presentes no repo** (contexto, fora do fluxo principal
documentado aqui): `coletar_gupy.py`, `coletar_linkedin_es.py`, `varredura.py`,
`ver_linkedin_es.py`. O coletor de LinkedIn é restrito ao ES e **não** usa
evasão anti-robô (a decisão de não burlar está na ADR-001). *A confirmar com o
Gabriel qual desses entra na arquitetura "oficial" do JobQuery v2.*

---

## 3. Padrão de dados: bronze → prata → ouro

Convenção de data warehouse (medalhão) adotada no CLAUDE.md (regra E5): primeiro
coleta tudo **cru** (bronze), depois classifica/limpa (prata), depois agrega para
decisão (ouro).

| Camada | O que é | Estado hoje |
|---|---|---|
| **Bronze** | Dado cru, como veio da fonte, sem transformar. 16 campos + descrição, `INSERT OR REPLACE` por id. | **PRONTO.** `dados/bronze_solides.db`, 66.155 vagas. |
| **Prata** | Dado limpo/tipado: salário parseado em número, datas normalizadas, modalidade/senioridade padronizadas, dedup entre fontes. | **A FAZER.** Hoje a limpeza é feita "na hora da leitura" (regex em `analise_mercado.py` e `ranking_skills`), não materializada. |
| **Ouro** | Agregados prontos para decisão: ranking de skills, retrato do mercado, cruzamento com macro (BCB/IBGE). | **PARCIAL / efêmero.** `analise_mercado.py` produz números de ouro, mas calculados em tempo de execução sobre o bronze — não há tabela ouro persistida. |

### Sobre o DuckDB
Os rascunhos (`docs/artigos/`) citam **DuckDB** como o warehouse analítico do
"JobQuery v2" (bronze SQLite → DuckDB → MCP → Power BI). **Isso ainda não existe
no código** — hoje tanto a coleta quanto as consultas MCP batem direto no SQLite.
A migração para DuckDB é **A FAZER** e está fundamentada na ADR-003
(simplicidade antes de otimizar: SQLite primeiro, DuckDB quando o volume/consulta
analítica justificar).

### Saída Power BI / alerta
Os rascunhos também citam **Power BI** e **alerta no celular** como saídas
(regra E5: 1 alerta para agir + 1 painel para analisar). Hoje a saída de análise
é **textual** (`analise_mercado.py`, `observabilidade.py`). Power BI e alerta são
**A FAZER**.

---

## 4. Decisões de arquitetura (índice)

As decisões que moldaram essa arquitetura estão registradas como ADRs em
[`adr/`](adr/):

- **ADR-001** — MCP/API oficial em vez de scraping do LinkedIn.
- **ADR-002** — Coletor idempotente e resumível.
- **ADR-003** — Bronze em SQLite primeiro, warehouse analítico (DuckDB) depois.
- **ADR-004** — MCP com validação + auditoria + rate-limit, **sem** token.
- **ADR-005** — Enriquecimento só com dado público agregado (LGPD by design).

---

## 5. O que NÃO existe ainda (honestidade de engenharia)

Para não vender o que não foi feito:
- Camada **prata** materializada (limpeza/tipagem persistida).
- Camada **ouro** persistida (hoje é recalculada a cada execução).
- **DuckDB** (warehouse analítico).
- **Power BI** e **alerta no celular** (saídas E5).
- Agendamento (o `rodar_radar.cmd` existe, mas *a confirmar com o Gabriel* se há
  agendador ligado — regra E4 pede "liga quando usa", não 24h).
- Testes automatizados além dos `--selftest` embutidos nos dois MCP servers e na
  observabilidade.
