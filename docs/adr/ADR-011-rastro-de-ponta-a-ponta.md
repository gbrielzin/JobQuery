# ADR-011 — Rastro da vaga do Kotlin ao Java

**Status:** Aceito (28/12/2026) · **Código:** `jvm/processor-java/.../Rastreio.java` e os dois `application.yml`

## Contexto
Havia log e métrica em cada serviço, mas nada ligava os dois. Se uma vaga demorasse, não dava para saber se foi no coletor, no Kafka ou no banco.

## Decisão
**OpenTelemetry**, com o identificador do rastro no cabeçalho da mensagem do Kafka (`traceparent`, padrão W3C). O consumidor lê em lote, então a ligação de cada mensagem é feita em `Rastreio.java`.
Fica **desligado por padrão**. Para ligar: `JOBQUERY_RASTREIO=true` nos dois serviços e um Jaeger na porta 4318.

## Resultado
20 vagas sintéticas enviadas, **20 seguidas de ponta a ponta**. No primeiro rastro: 122,6 ms no envio e 91,0 ms para limpar e gravar. É a primeira mensagem, com os serviços ainda aquecendo; não é medida de desempenho.

## O que se perdeu
- 26 bibliotecas a mais (163 → 189), com 0 falhas conhecidas.
- O tempo no Java é o do lote inteiro, não o de uma vaga sozinha.
- A vazão com o rastro ligado **não foi medida**.

## Se escalar (plano)
Guardar só uma parte dos rastros, por exemplo 1%, e todos os que deram erro.
