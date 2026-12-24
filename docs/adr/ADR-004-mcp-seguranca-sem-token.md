# ADR-004 — No MCP próprio: validação + auditoria + rate-limit, SEM token

**Status:** Aceito (24/12/2026) · **Referência:** `radar/SECURITY.md`

## Contexto
`mcp_mercado.py` ("JobMarket BR") é um MCP server **local** que roda por
**stdio**: o cliente (Claude, etc.) inicia o processo na mesma máquina e conversa
por entrada/saída padrão. **Não abre porta de rede.** Quem consegue falar com o
processo já tem shell do mesmo usuário do SO — já é confiável. A superfície de
ataque real não é "invasor remoto", é **entrada malformada/abusiva de um modelo
ou cliente** que poderia degradar o processo ou passar lixo ao SQL. O threat
model completo está em `radar/SECURITY.md`.

## Decisão
Implementar os controles que fazem sentido para o modelo stdio local, via um
decorator único `seguro(func)` na ordem **validar → rate-limit → executar →
auditar**:
1. **Validação de entrada** antes do SQL (`limit` inteiro 1–50; strings ≤ 60
   chars, sem caracteres de controle). Defense-in-depth: as queries já usam
   parâmetros ligados (`?`), a validação corta lixo cedo.
2. **Rate limit** em processo (60 chamadas/min por tool, janela deslizante) —
   contra loop acidental de um modelo martelando o banco.
3. **Auditoria append-only** (`dados/audit_log.jsonl`, 1 linha JSON por chamada),
   best-effort (nunca derruba a tool).

E **deliberadamente NÃO** implementar token/autenticação. O transporte é stdio
local; um token no mesmo repositório não adiciona segurança (quem roda o processo
teria o token também) e só cria um segredo para gerir e vazar. **Hoje seria
teatro de segurança.** Autenticação passaria a fazer sentido se um dia o servidor
fosse exposto por HTTP/SSE para fora da máquina — aí o controle certo seria
TLS + credencial no transporte, não no código da tool.

## Consequências / Trade-offs
- **Ganhou:** controles proporcionais à ameaça real; `functools.wraps` preserva
  nome/docstring/assinatura, então o schema MCP das 4 tools continua idêntico ao
  da tool crua; trilha de auditoria que alimenta a observabilidade (ADR correlato
  via `observabilidade.py`); threat model honesto e documentado.
- **Abriu mão de:** autenticação, criptografia, rate-limit persistente/
  distribuído e proteção contra usuário do SO já comprometido — todos **fora de
  escopo** e listados como tais em `SECURITY.md` ("o que este servidor NÃO faz").
- **Condição de revisão:** expor o servidor por rede reabre esta decisão
  (passaria a exigir TLS + token).
