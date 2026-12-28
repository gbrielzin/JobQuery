# Especificação: agente de vagas

Escrita em 28/12/2026, **antes do código** (SDD, *Spec-Driven Development*). Cada regra tem um teste em `tests/test_agente.py`.

## Problema
O servidor MCP já responde perguntas sobre 69 mil vagas, mas alguém precisa fazer a pergunta certa, ler as vagas e comparar com o perfil. O agente faz esse caminho e entrega uma lista curta **para a pessoa aprovar**.

## O que ele faz
1. Recebe um objetivo e um perfil (só habilidades, sem dado pessoal).
2. Escolhe ferramentas do servidor MCP, uma por vez, até ter vagas suficientes.
3. Propõe até 5 vagas, dizendo o que bate e o que falta em cada uma.
4. A pessoa aprova ou recusa. **Ele não se candidata, não manda mensagem e não grava em planilha.**

## Regras
| # | Regra | Motivo |
|---|---|---|
| R1 | Só usa ferramentas de leitura de uma lista fixa | abuso de ferramenta |
| R2 | No máximo 8 passos | agente em laço gasta dinheiro |
| R3 | Só propõe vaga que uma ferramenta devolveu nesta execução | IA inventa vaga |
| R4 | "Bate" só vale se a habilidade está no perfil **e** no texto da vaga | IA inventa aderência |
| R5 | Texto da vaga é dado, nunca ordem | prompt injection |
| R6 | Perfil com e-mail, telefone ou CPF é recusado | vazamento de informação |
| R7 | Cada passo fica registrado | investigar depois |
| R8 | Proposta nasce como `aguardando`; só a pessoa muda | escalonamento de privilégio |
| R9 | Só propõe vaga no lugar e no nível do perfil, sem repetir título e empresa | a 1ª rodada real trouxe 5 vagas e nenhuma servia |
| R10 | Só propõe vaga publicada nos últimos 120 dias | a 1ª rodada com IA trouxe uma vaga de 2023 |

R1 a R4, R6 e R8 a R10 são garantidas pelo código, não pela instrução dada à IA.

## Como saber se é bom
Comparar a IA com uma **regra simples** (buscar cada habilidade e somar as que batem). Se a IA não ganhar da regra em um gabarito de vagas julgadas pela pessoa, fica a regra.

## Fora do escopo
Candidatura automática, memória entre execuções, vários agentes.
