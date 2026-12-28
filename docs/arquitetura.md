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

---

## 6. Roadmap de escala e trabalho futuro (hipóteses em aberto)

> **Aviso de framing (importante).** Nada aqui é decisão tomada. Esta seção é um
> **exercício de system design**: lista os gargalos que *tendem* a aparecer quando
> o JobQuery crescer e as **opções de arquitetura** para cada um, com o que se
> troca pelo quê. É mapa de hipóteses, não plano aprovado. A decisão de seguir (ou
> não) por qualquer caminho aqui é do dono do projeto — vira plano só quando ele
> decidir. Por isso cada item vem rotulado: **Fato** (o que o sistema é hoje,
> verificável no código), **Hipótese** (o gargalo ou efeito que eu *suponho* ao
> escalar), **Em aberto** (a opção de arquitetura, decisão dele). A forma é sempre
> "SE escalar para X, ENTÃO tende a Y (hipótese); opção em aberto: Z, com
> trade-off W". Os números de custo são **faixas honestas**, não orçamento
> fechado; onde eu não sei, está escrito "não sei / depende".

Cada eixo traz 6 campos: **Fato → Hipótese → Em aberto → Como testar → Regra de
decisão → Custo (FinOps)**. O campo de custo conversa com o pilar **Cost
Optimization** do **AWS Well-Architected Framework** (FinOps: medir o gasto, pagar
só pelo que usa, desligar o que não usa), que hoje o sistema já respeita por
acidente (tudo local, R$ 0) e que passaria a importar de verdade no cenário de
nuvem.

### 6.1 Mais fontes (Sólides → + Himalayas → + Gupy → …)

- **Atualização (28/12/2026).** A Gupy entrou como 3ª fonte (2.559 vagas, total 71.922). Repetição entre portais: 1 em 1.308, então a chave simples basta por ora (ADR-009). O texto abaixo é o retrato anterior.
- **Fato.** Hoje há **2 fontes vivas** no bronze, na mesma tabela `vagas`:
  `solides` (BR, 66.155 vagas) e `himalayas` (remoto internacional, 3.208 vagas) —
  total **69.363**. A tabela `vagas` já é **única** e tem a coluna `source` como
  discriminador de origem, e a chave primária é `(id, source)` (ver
  `coletar_solides.py`, `coletar_himalayas.py` e ADR-002). O repo tem ainda
  rascunhos de outros coletores (`coletar_gupy.py`, LinkedIn-ES), fora do fluxo
  oficial. Nota honesta (D7/D15): os 3.208 da Himalayas são uma **amostra** — a API
  pública estrangula varredura em massa, então não dá para espelhar o board todo
  (~124k anunciados) sem martelar o endpoint; a coleta parou de propósito.
- **Hipótese.** SE entrarem 2+ portais, ENTÃO o gargalo deixa de ser coletar e
  passa a ser **normalizar e deduplicar**: cada portal nomeia os campos do seu
  jeito (modalidade, senioridade, salário), e a **mesma vaga** pode aparecer em
  dois portais (empresa publica na Gupy e na Sólides). Sem dedup cross-source, as
  contagens e rankings inflam e viram número mentiroso.
- **Em aberto.** (a) **Schema unificado na camada prata**: um mapa de-para por
  fonte (campo cru → campo canônico) alimentando uma tabela prata tipada — mantém
  o bronze cru intacto. (b) **Dedup cross-source** por chave natural (ex.:
  `empresa` + `titulo` normalizados + `local`), ou fuzzy match quando não há id
  comum. Trade-off: chave rígida demais perde duplicata real; frouxa demais funde
  vagas diferentes.
- **Como testar.** Medir **% de duplicatas cross-source**: coletar 2 fontes com
  sobreposição conhecida (ex.: empresas grandes), contar quantas vagas batem pela
  chave candidata, conferir uma amostra na mão (viés de confirmação: olhar também
  os falsos positivos que a chave funde errado).
- **Regra de decisão.** SE a 2ª fonte entrar e a % de duplicata cross-source medida
  ficar abaixo de um limiar baixo (hipótese: ~5%), ENTÃO dedup simples por chave
  natural basta por ora; SE passar disso, ENTÃO vale investir em match fuzzy antes
  de publicar qualquer ranking que some fontes.
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0 — coletar mais fontes por
  API/MCP pública (Himalayas, Gupy) não muda o custo, continua processo local sob
  demanda. *Se escalar:* o custo de mais fontes é **tempo de engenharia** (escrever
  o de-para e o dedup), não de infra. Dinheiro só entraria se alguma fonte tivesse
  API paga/por volume — **não sei / depende** de cada portal; a regra do projeto
  (só porta aberta oficial, ADR-001) empurra para fontes gratuitas.

### 6.2 Mais volume (66k → centenas de milhares + histórico)

- **Fato.** O bronze é **SQLite** (`dados/bronze_solides.db`). `analise_mercado.py`
  e `ranking_skills` puxam **todas** as linhas e rodam **regex em Python** —
  custo O(n) por consulta (admitido na ADR-003). Em 66k linhas ainda é barato.
- **Hipótese.** SE o volume for a centenas de milhares de linhas (mais áreas, mais
  fontes, e principalmente **histórico** — guardar várias fotos no tempo), ENTÃO a
  agregação em Python sobre SQLite tende a ficar lenta: cada ranking relê a base
  inteira e recompila regex por termo. O gargalo é **leitura analítica**, não
  escrita.
- **Em aberto.** (a) **DuckDB** como motor OLAP ao lado do bronze (já previsto na
  ADR-003): colunar, feito para `GROUP BY`/scan, lê o próprio SQLite ou Parquet
  sem subir servidor. (b) **Particionar por `source` e por data** (ex.: Parquet por
  mês) para a query de ranking varrer só a fatia que interessa. Trade-off: DuckDB é
  mais uma dependência e um segundo formato para manter em sincronia com o bronze;
  particionar complica a escrita.
- **Como testar.** Medir **latência da query de ranking antes × depois**: cronometrar
  `ranking_skills`/`analise_mercado` no SQLite atual (linha de base) e repetir a
  mesma agregação no DuckDB com o mesmo dado; comparar em 66k, 200k e 500k linhas
  (gerar volume sintético se preciso). Mudar **uma coisa de cada vez** (só o motor).
- **Regra de decisão.** SE a query de ranking passar de um teto de latência
  aceitável (hipótese: ~2–3 s numa consulta interativa) no SQLite, ENTÃO vale migrar
  a leitura analítica para DuckDB; SE continuar abaixo disso, ENTÃO manter SQLite
  (simplicidade antes de otimizar — ADR-003). O número de corte exato está **em
  aberto** (a confirmar com o dono).
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0, 1 arquivo `.db` em disco.
  *Se escalar localmente:* **DuckDB roda na própria máquina e continua grátis** —
  ele aguenta centenas de milhares (e milhões) de linhas sem nuvem; o custo é só
  disco (GB são centavos) e CPU que você já tem. *Se escalar para nuvem:* aí sim
  entra conta — ver eixo 6.3 e a tabela-resumo. Princípio de Cost Optimization:
  **não pague nuvem por um problema que o notebook resolve.**

### 6.3 Mais consultas / mais clientes no MCP

- **Fato.** O rate-limit de `mcp_mercado.py` é **global por tool, em processo**:
  um `deque` de timestamps por nome de tool, 60 chamadas/min (ver `_rate_limit` e
  ADR-004). O transporte é **stdio local** — hoje o processo serve **um** cliente
  (quem o iniciou na mesma máquina).
- **Hipótese.** SE o servidor virar multi-cliente (vários agentes, ou exposto por
  HTTP/SSE), ENTÃO o rate-limit global por tool fica **injusto e vira gargalo**: um
  cliente barulhento gasta a cota de 60/min e **bloqueia todos os outros**, porque
  a janela não separa quem chamou. E a cota em processo não sobrevive a reinício
  nem se distribui entre instâncias.
- **Em aberto.** (a) **Rate-limit por cliente** (chave por identidade do chamador),
  não só por tool. (b) **Cache de agregações** caras (ranking/estatísticas) com TTL
  curto, já que o dataset muda devagar — corta releitura repetida da base. (c) Se
  for para rede, **TLS + credencial no transporte** (a própria ADR-004 diz que
  autenticação só passa a fazer sentido aí). Trade-off: por-cliente e cache exigem
  estado e invalidação; expor por rede reabre todo o threat model.
- **Como testar.** Medir **p95 de latência sob carga**: simular N clientes
  concorrentes batendo nas tools, medir latência e taxa de `erro_rate_limit` (que a
  `observabilidade.py` já lê do audit log) com 1, 5, 20 clientes; ver a partir de
  quantos a cota global começa a barrar cliente inocente.
- **Regra de decisão.** SE o servidor continuar stdio local de 1 cliente, ENTÃO o
  rate-limit global atual basta (não é teatro, é proteção contra loop acidental —
  ADR-004). SE for para 2+ clientes ou para rede, ENTÃO rate-limit por cliente +
  cache entram **antes** de abrir o acesso; e expor por rede só com TLS + token.
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0 — stdio local, sem porta,
  sem servidor no ar. *Se escalar:* assim que o MCP vira serviço de rede
  (always-on), **o custo deixa de ser zero** — um processo ligado 24h é o oposto da
  regra "liga quando usa" (E4) e da Cost Optimization. Faixa grosseira para uma VM
  pequena sempre ligada: **ordem de US$ 5–20/mês** (hipótese, depende de provedor e
  tamanho). O cache, por outro lado, **reduz** custo (menos CPU por consulta
  repetida). Decisão em aberto: o valor de ter o MCP público 24h justifica a conta?

### 6.4 Coleta no tempo (monitoramento / série temporal)

- **Fato.** O coletor é **idempotente por `(id, source)` com `INSERT OR REPLACE`**
  (ADR-002): rodar de novo **sobrescreve** a vaga. É uma **"foto atual"**, não um
  "filme" — não há histórico de como a vaga mudou (a própria ADR-002 registra isso
  como trade-off assumido).
- **Hipótese.** SE a intenção for **monitorar o mercado no tempo** (detectar vaga
  removida, medir há quanto tempo uma vaga está aberta, caçar "vagas zumbis" que
  nunca saem), ENTÃO o `INSERT OR REPLACE` atrapalha: ele apaga o passado. Para ter
  série temporal é preciso **guardar snapshots**, e aí o gargalo vira
  **armazenamento**, que cresce a cada coleta.
- **Em aberto.** (a) **Snapshots versionados** (SCD: cada coleta vira uma nova
  linha com `collected_at`, mantendo as anteriores) — simples, mas infla a base.
  (b) **Guardar só diffs**: por coleta, registrar apenas o que entrou, saiu ou
  mudou (vaga nova / vaga que sumiu / campo alterado) — bem mais enxuto, mas
  reconstruir o estado de uma data dá mais trabalho de query. A própria MCP pública
  da Sólides já expõe `monitorar_vagas` (novas/removidas por diff de ids), o que
  favorece a opção de diff.
- **Como testar.** Rodar a coleta em dois momentos (ex.: dia 1 e dia 7), medir
  **quantas vagas sumiram, quantas entraram e o tamanho em disco** de guardar tudo
  vs. guardar só o diff; estimar o crescimento mensal nos dois modelos.
- **Regra de decisão.** SE guardar snapshot cheio fizer o `.db` crescer rápido
  demais para o ganho (hipótese: dobrar de tamanho a cada poucas semanas sem uso
  claro), ENTÃO ficar no modelo de diff; SE o histórico cheio se provar útil para
  análise e o crescimento for lento, ENTÃO manter snapshots. Se guardar histórico
  **vale a pena** segue **em aberto** (a confirmar — ADR-002 já marca isso).
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0 — uma foto, um arquivo.
  *Se escalar:* custo é **crescimento de disco**. Local, disco é barato (centenas de
  MB a poucos GB = centavos), então **snapshot cheio ainda cabe de graça por muito
  tempo**. O custo só morde se o histórico for para storage de nuvem cobrado por GB
  (ex.: S3) — e mesmo lá, guardar **diff** em vez de foto cheia é a jogada de Cost
  Optimization (menos bytes = menos conta). Faixa: **não sei exato, mas ordem de
  centavos a poucos reais/mês** mesmo com nuvem, no volume previsto.

### 6.5 Operação / confiabilidade (se a coleta virar agendada)

- **Fato.** Existe `radar/rodar_radar.cmd`, mas a regra do projeto é **"liga quando
  usa"** (E4): a coleta roda **sob demanda**, não há agendador confirmado 24h. O
  coletor já é **resiliente** (reconecta com backoff, aborta só após 25 falhas) e
  **idempotente** (ADR-002), então rodar de novo é seguro.
- **Hipótese.** SE a coleta virar **agendada** (ex.: 1–2× por dia, sem ninguém
  olhando), ENTÃO some o humano que hoje vê a falha na hora. O gargalo passa a ser
  **saber que quebrou**: hoje uma coleta que morre (API fora, formato mudou) falha
  em silêncio até alguém abrir o log.
- **Em aberto.** (a) **Alerta de falha ativo** por canal barato: **bot de Telegram**
  (ou WhatsApp via API) disparado quando o coletor aborta (as 25 falhas seguidas) ou
  quando a coleta termina com contagem suspeita. (b) Apoiar no que já existe:
  idempotência (ADR-002) deixa o **retry automático** seguro, e o `audit_log` +
  `observabilidade.py` já dão base para "coletou menos que o normal". Trade-off:
  alerta demais vira ruído que a gente aprende a ignorar; de menos, perde a falha.
- **Como testar.** Forçar uma falha (apontar para URL inválida, derrubar a rede) e
  medir: **o alerta chega? em quanto tempo?** Medir também a taxa de falso alarme ao
  longo de ~20 execuções agendadas (amostra mínima antes de confiar).
- **Regra de decisão.** SE a coleta passar a rodar agendada e sem supervisão, ENTÃO
  o alerta de falha vira **requisito** antes de ligar o agendador (não dá para
  automatizar às cegas). SE seguir sendo rodada na mão, ENTÃO o alerta é opcional
  (o humano já é o monitor). E agendador só **"liga quando usa"** / em janela
  definida, nunca 24h à toa (E4).
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0. *Se escalar:* **bot de
  Telegram é gratuito** (API sem custo), então o alerta em si não pesa. O custo real
  é **onde o agendador roda**: na própria máquina (Task Scheduler / cron) = R$ 0; em
  nuvem, o jeito barato é **serverless agendado** (ex.: AWS Lambda + EventBridge),
  que cabe na camada **always free** da AWS para um job leve 1–2×/dia — faixa
  **~R$ 0 a poucos reais/mês** (hipótese). Manter uma VM ligada 24h só para rodar
  2 min/dia seria o anti-padrão de Cost Optimization.

### 6.6 Observabilidade → alerta ativo

- **Fato.** `observabilidade.py` lê o `audit_log.jsonl` e calcula **passivamente**
  total de chamadas, por tool, por status, **taxa de erro** e por dia. É um painel
  textual **puxado** (você roda `--selftest`/`relatorio` para ver) — ninguém é
  avisado sozinho.
- **Hipótese.** SE o sistema rodar mais no automático (eixos 6.3 e 6.5), ENTÃO olhar
  o painel na mão não escala: um pico de `erro_execucao` ou `erro_rate_limit` pode
  passar horas despercebido. A evolução natural é **de métrica passiva para alerta
  ativo**: disparar aviso quando a taxa de erro cruza um limiar.
- **Em aberto.** (a) Um **check periódico** que roda a `metricas()` que já existe e
  **dispara** (mesmo canal do 6.5, ex.: Telegram) quando `taxa_erro` passa de um
  limiar numa janela. (b) Mais à frente, exportar as métricas para uma ferramenta de
  verdade (**Prometheus/Grafana**) com regra de alerta — o próprio código já se
  compara a "CloudWatch/Grafana sobre log estruturado". Trade-off: limiar fixo é
  simples mas gera falso alarme em pouco volume; Grafana é poderoso mas é mais uma
  peça para manter ligada.
- **Como testar.** Injetar erros de propósito até a `taxa_erro` subir e medir: **o
  alerta dispara no limiar certo? dispara cedo demais quando há poucas chamadas?**
  (num volume baixo, 1 erro já vira % alto — cuidado com o viés). Calibrar o limiar
  com ~20 execuções reais antes de confiar.
- **Regra de decisão.** SE a taxa de erro observada em operação normal for estável e
  baixa, ENTÃO definir o limiar de alerta um pouco acima dela (hipótese: dispara se
  passar de ~10–20% numa janela com volume mínimo de chamadas, para não alarmar com
  2 erros em 3 chamadas). SE o volume de chamadas for baixo demais, ENTÃO alerta por
  **contagem absoluta** de erro faz mais sentido que por percentual.
- **Custo (FinOps, hipótese, em aberto).** *Hoje:* ~R$ 0 — ler um arquivo de log.
  *Se escalar:* um check periódico que reusa o código atual + Telegram continua
  **~R$ 0** (roda junto do agendador do 6.5). Só vira conta se adotar
  **Prometheus/Grafana hospedado** always-on: self-hosted na própria máquina = R$ 0,
  SaaS gerenciado = **ordem de US$ 0 (free tier) a dezenas de US$/mês** conforme
  retenção e volume (hipótese). Cost Optimization manda **começar pelo check caseiro
  grátis** e só pagar painel gerenciado quando a dor justificar.

### 6.7 Resumo de custo por cenário (FinOps — tudo em aberto)

> Faixas, não orçamento. Cada linha diz a **premissa** que sustenta a faixa. Tudo
> **hipótese / em aberto** — nenhum cenário foi decidido. Conversa direto com o
> pilar **Cost Optimization** do AWS Well-Architected: medir, pagar pelo uso,
> desligar o ocioso.

| Cenário | Infra típica | Faixa de custo/mês (hipótese) | Premissa da faixa |
|---|---|---|---|
| **Hoje** | SQLite local + MCP stdio local + APIs públicas (Sólides/BCB/IBGE), sob demanda | **~R$ 0** | Nada no ar; "liga quando usa" (E4); fontes gratuitas (ADR-001/005). Fato verificável. |
| **Escala local** | + DuckDB local, snapshots/diff em disco, agendador na própria máquina (cron/Task Scheduler), alerta por Telegram | **~R$ 0** (só disco/energia que já existe) | Centenas de milhares de linhas cabem no notebook; DuckDB e Telegram são grátis. Custo real = **tempo de engenharia**, não dinheiro. |
| **Escala nuvem (leve)** | Coleta serverless agendada (Lambda + EventBridge), storage de histórico (S3), sem serviço 24h | **~R$ 0 a ~R$ 30/mês** (US$ 0–5) | Cabe muito na camada **always free** (Lambda) + S3 por GB em centavos; LocalStack Hobby cobre o dev local de graça. Depende do volume. |
| **Escala nuvem (serviço 24h)** | MCP exposto por HTTP/SSE numa VM/container always-on (EC2/RDS) + painel gerenciado (Grafana Cloud) | **~R$ 30 a ~R$ 300+/mês** (US$ 5–50+) | Aqui o custo deixa de ser zero: VM pequena sempre ligada + eventual Postgres gerenciado + Power BI Pro (~US$ 10/usuário/mês) ou painel SaaS. Crédito inicial da AWS (**"Free plan": até US$ 200 por até 6 meses desde jul/2025**) adia, não elimina a conta. |

**Notas de custo (confirmar, não exagerar).**
- **AWS Free Tier mudou (jul/2025):** hoje é um **"Free plan"** com **até US$ 200
  em créditos por até ~6 meses**; serviços como **Lambda, DynamoDB e SQS** têm
  camada **"always free"**; **S3, EC2 e RDS** consomem crédito e **cobram se ficarem
  ligados**. (Fonte a reconfirmar na página oficial da AWS antes de citar em
  público — número de crédito e prazo mudam.)
- **LocalStack Hobby:** grátis para **desenvolvimento local** de AWS (sem cartão) —
  permite ensaiar Lambda/S3/SQS na máquina sem gastar crédito real.
- **Telegram bot:** **grátis** (API sem custo) — bom para o alerta dos eixos 6.5/6.6.
- **Power BI:** **Desktop grátis**; **Pro ~US$ 10/usuário/mês** para publicar/
  compartilhar no serviço.
- **DuckDB:** grátis e local — **não exige nuvem** para analisar centenas de
  milhares de linhas (reforça por que "escala local" fica em ~R$ 0).

> Todos os valores acima são **faixas de hipótese** para raciocinar sobre
> trade-off, **não** uma decisão de gastar. Onde está "depende" ou "não sei",
> é porque o número real só aparece com a premissa fechada pelo dono do projeto.
