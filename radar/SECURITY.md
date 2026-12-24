# SECURITY — MCP `mcp_mercado.py` (JobMarket BR)

Modelo de ameaça honesto deste servidor MCP. Documenta só o que o código faz
hoje — sem controles inventados.

## O que este servidor é

- Um **MCP server local** (`from mcp.server.mcpserver import MCPServer`) que roda
  por **stdio**: o processo é iniciado pelo cliente (Claude, etc.) na mesma
  máquina e conversa por entrada/saída padrão. **Não abre porta de rede.**
- **Read-only.** As 4 tools (`estatisticas`, `ranking_skills`, `amostra`,
  `contar`) só fazem `SELECT` num SQLite local (`dados/bronze_solides.db`,
  tabela `vagas`). Não há `INSERT/UPDATE/DELETE`, nem DDL, nem `ATTACH`.
- O dado é **público e agregado**: vagas coletadas de um portal de empregos.
  Não há segredo embutido no código, nem token, nem credencial.

## Modelo de ameaça (o que protegemos e o que não)

| Ativo | Exposição | Decisão |
|---|---|---|
| Banco de vagas (público) | leitura | aceitável — é dado público |
| Integridade do banco | escrita | tools são read-only; nada escreve |
| Segredos / credenciais | — | não existem aqui |
| PII | — | só o que a fonte já publicou (ver LGPD) |
| Disponibilidade do processo | abuso de chamadas | rate limit em processo |
| Rastreabilidade | quem chamou o quê | audit log append-only |

Quem chama as tools é o **cliente MCP local**, já confiável (roda no mesmo
usuário do SO). A superfície de ataque real não é "um invasor remoto", e sim:
**entrada malformada/abusiva vinda de um modelo ou de um cliente** que poderia
degradar o processo ou passar lixo ao SQL.

## Por que NÃO há token/autenticação

Porque o transporte é **stdio local**, não rede. Quem consegue falar com o
processo já tem acesso de shell ao usuário — um token no mesmo repositório
não adicionaria segurança real (ele teria o token também) e só criaria um
segredo para gerir e vazar. Autenticação passaria a fazer sentido **se** um
dia este servidor fosse exposto por HTTP/SSE para fora da máquina; aí o
controle certo seria TLS + token/credencial no transporte, não no código da
tool. Hoje seria teatro de segurança.

## Controles implementados

### 1. Validação de entrada (antes do SQL)
Toda tool é embrulhada e os parâmetros são validados **antes** de chegar ao
banco (`_validar`):
- `limit`: inteiro entre **1 e 50** (rejeita `bool`, não-inteiro e fora da faixa).
- `area`, `modalidade`, `termo`, `senioridade`: string de **≤ 60 caracteres**,
  **sem caracteres de controle** (`ord < 32` ou `127`).

Entrada inválida levanta `SecurityError` com mensagem clara — não "passa" ao
SQL. Observação: as queries já usam **parâmetros ligados** (`?`), então não há
concatenação de string de usuário no SQL; a validação é uma segunda camada
(defense-in-depth) que corta lixo cedo e evita LIKE absurdo / abuso de `limit`.

### 2. Rate limiting simples em processo
Janela deslizante por tool: **no máximo 60 chamadas por minuto por tool**
(`_rate_limit`, com `deque` de timestamps e `threading.Lock`). Ao estourar,
levanta `SecurityError` clara **e registra no audit** (`erro_rate_limit`).
É em memória do processo — reinício zera a janela. Suficiente para o objetivo
(evitar loop acidental de um modelo martelando o banco); não é proteção
distribuída contra DDoS, que não faz sentido num servidor stdio local.

### 3. Auditoria append-only
Toda chamada grava **uma linha JSON** em `dados/audit_log.jsonl`
(`_auditar`), aberto sempre em modo `"a"` (**append-only, nunca sobrescreve**),
com lock. Cada linha tem:
- `ts` — timestamp ISO 8601 em UTC;
- `tool` — nome da tool;
- `args` — resumo dos argumentos não-nulos (strings truncadas em 40 chars);
- `status` — `ok`, `erro_validacao`, `erro_rate_limit` ou `erro_execucao`;
- `detalhe` — mensagem, quando houver erro.

A escrita do audit é **best-effort**: se o disco falhar, a tool não quebra
(a auditoria nunca derruba a resposta). A pasta `dados/` é **gitignorada**, então
o log não vaza no Git.

### 4. Wrapper único (sem repetir código)
O decorator `seguro(func)` embrulha cada tool na ordem
**validar → rate-limit → executar → auditar**. Usa `functools.wraps`, então
nome, docstring e **assinatura** originais são preservados — o schema MCP
gerado por `inspect.signature` continua idêntico ao da tool crua, e as 4 tools
funcionam igual para o cliente.

## LGPD by design

- Só **dado público e agregado** de vagas (nenhum dado de candidato, CPF,
  e-mail ou telefone é coletado ou exposto por estas tools).
- As saídas são majoritariamente **agregadas** (contagens, distribuições,
  ranking de skills). `amostra` lista campos públicos da própria vaga
  (título, empresa, local, modalidade, senioridade, salário) — o que o portal
  de origem já publicou.
- Minimização: nenhuma PII além da já publicada pela fonte; nada é enriquecido
  nem cruzado com pessoa física.

## O que este servidor NÃO faz (para não enganar)

- Não autentica nem autoriza chamadas (ver "Por que NÃO há token").
- Não criptografa nada (não há segredo; transporte é stdio local).
- O rate limit não é persistente nem distribuído.
- Não valida o **conteúdo** semântico do banco (confia no dado já coletado).
- Não há proteção contra um usuário do SO já comprometido — fora do escopo.
