# job-search-pipeline

O funil da minha busca de emprego, com número em cada etapa: **achar vagas → entender o mercado → acompanhar os processos**.

Antes eram três pastas soltas (`radar-vagas`, `automacao-vagas-n8n` e o estudo de stack dentro do Gabriel_SA). Juntei em 19/12/2026.

```
radar/     coleta de vagas da Gupy (Python + SQLite)          → radar/dados/vagas.db
analises/  perguntas sobre o mercado, uma pasta por análise   → scripts + CSV/XLSX
inbox/     e-mails de processo seletivo → n8n → IA → planilha → Carreira/Vagas/candidaturas.xlsx
```

## Números (medidos em 19/12/2026, o "antes" do projeto junto)
| Etapa | Número | Fonte |
|---|---|---|
| Radar | **13.174 vagas vistas → 1.264 únicas (−90%)**, 0 erros em 1.150 páginas, 14 rodadas (24 a 26/11) | tabelas `rodadas` e `vagas` |
| Análises | 11 análises (SP × MG, ADM × TI, estágios, logística, cyber, stack de backend com 142 vagas + 32 relatos de júnior) | `analises/` |
| Candidaturas | **207** (21/03 a 03/12): 147 sem resposta (71%), 18 vagas encerradas, ~16 não avançaram, 5 entrevistas | coluna Status da `candidaturas.xlsx` (classificação automática; ~20 linhas de texto livre ficaram fora das categorias) |
| Inbox | **151 e-mails** de processo lidos e resumidos pela IA | `inbox/dados/inbox_vagas.jsonl` |

Busca de emprego pausada até 18/01/2027 (decisão de 18/12). O inbox continua rodando 2x por dia.

## Como rodar
- **Radar:** `radar/rodar_radar.cmd` (deixa aberto; 3 voltas).
- **Inbox:** roda sozinho pelas tarefas agendadas "n8n vagas manha/noite" (7h45 e 19h45): liga o Docker, roda o n8n 10 min, desliga. Detalhes em `inbox/README.md`.
- **Análises:** cada pasta tem o próprio script; rodar de dentro da pasta.

## Fora do git (dado pessoal ou de terceiros)
E-mails de recrutadores (`inbox/dados/`), o banco de vagas (`radar/dados/`), a planilha de candidaturas (fica no Gabriel_SA) e os perfis/relatos brutos do estudo de stack.

## Antes × depois da coleta (medido em 20/12/2026, varredura do ES ainda rodando)
Para juntar ~1.250 vagas únicas:

| | Antes (radar por palavra-chave, 24–26/11) | Depois (varredura por estado + bola de neve) | Mudança |
|---|---|---|---|
| Tempo | 89,7 min | 25,9 min | **−71%** |
| Pedidos ao portal | 1.150 | 542 | **−53%** |
| Vagas únicas por pedido | 1,10 | 2,30 | **+109%** |
| Vagas repetidas no que chega | 90% | 67% | −23 pontos |
| Erros | 0 | 0 | = |

Cuidado ao contar: mudaram duas coisas ao mesmo tempo. A **pausa** caiu de 3–6 s para 2 s (explica a maior parte dos +63% de pedidos por minuto) e o **método** mudou (explica os +109% de vagas por pedido). O escopo também é outro (antes: palavras de dados/TI no Brasil; depois: todas as áreas no ES).
