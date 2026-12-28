# ADRs do JobQuery

**ADR** = *Architecture Decision Record* (Registro de Decisão de Arquitetura).
É um arquivo curto que guarda **uma** decisão técnica importante: o contexto em
que ela foi tomada, a decisão em si e as consequências (o que se ganhou e o que
se abriu mão). A ideia vem do engenheiro Michael Nygard (2011): em vez de a
razão de uma escolha virar lenda oral que se perde, ela fica escrita e datada ao
lado do código. Quem chega depois (ou o próprio autor seis meses depois) entende
**por que** está daquele jeito — não só **o que** está lá.

Analogia: é a "ata de reunião" da arquitetura. Cada ADR responde "por que
decidimos isso?" com data e trade-off, igual a um `commit` explica uma mudança
de código.

## Formato (padrão)
Cada ADR tem: **Título · Status · Contexto · Decisão · Consequências/Trade-offs.**
- **Status:** `Proposto`, `Aceito`, `Substituído por ADR-XXX` ou `Obsoleto`.
- Um ADR não se reescreve quando a decisão muda: cria-se um novo que
  **substitui** o antigo (mantém o histórico).

## Índice
| ADR | Decisão | Status |
|---|---|---|
| [ADR-001](ADR-001-mcp-oficial-em-vez-de-scraping.md) | MCP/API oficial em vez de scraping do LinkedIn | Aceito |
| [ADR-002](ADR-002-coletor-idempotente-resumivel.md) | Coletor idempotente e resumível | Aceito |
| [ADR-003](ADR-003-bronze-sqlite-depois-duckdb.md) | Bronze em SQLite primeiro, DuckDB depois | Aceito |
| [ADR-004](ADR-004-mcp-seguranca-sem-token.md) | MCP com validação/auditoria/rate-limit sem token | Aceito |
| [ADR-005](ADR-005-enriquecimento-so-dado-publico.md) | Enriquecimento só com dado público agregado (LGPD) | Aceito |
| [ADR-006](ADR-006-checagem-de-seguranca-no-ci.md) | Checagem de segurança no CI e Spring Boot 4.2.1 | Aceito |
| [ADR-007](ADR-007-resposta-da-ia-nao-e-confiavel.md) | Resposta da IA tratada como entrada não confiável | Aceito |
| [ADR-008](ADR-008-terraform-e-alarme-de-silencio.md) | Terraform e alarme para quando nada roda | Aceito, não aplicado |
| [ADR-009](ADR-009-agente-propoe-codigo-garante.md) | O agente propõe, o código garante e a pessoa decide | Aceito; a IA ainda não venceu a regra |
| [ADR-010](ADR-010-dynamodb-para-vagas-vistas.md) | DynamoDB para lembrar quais vagas já foram vistas | Aceito, não aplicado |
| [ADR-011](ADR-011-rastro-de-ponta-a-ponta.md) | Rastro da vaga do Kotlin ao Java | Aceito |
