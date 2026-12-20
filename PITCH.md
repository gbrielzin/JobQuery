# Pitch do JobQuery (para ensaiar em voz alta)

Regra: só número medido. Número de teste de carga **sempre** dito como teste de carga.
Os números estão em `README.md` (o antes, em Python) e em `jvm/resultados_carga.csv` (a JVM).

## Contexto: a pergunta que motivou a troca
"Eu nunca entendi por que os bancos usam Java." Então refiz o meu pipeline em Kotlin, Java e Kafka e medi.
- **Legado, em parte:** os bancos se informatizaram com COBOL; o Java (1995) virou o padrão das grandes empresas e reescrever é caro.
- **Mas não só:** bancos novos (C6, com Kotlin) também escolhem a JVM. Os motivos técnicos:
  1. **Tipagem estática:** o compilador confere os tipos antes de rodar (a comanda conferida no caixa antes de ir para a cozinha). No Python, o erro aparece só na hora que roda.
  2. **Concorrência:** a JVM roda tarefas em paralelo de verdade; o Python tradicional tem o GIL (Global Interpreter Lock), uma trava que deixa uma tarefa usar o processador por vez.
  3. **Ecossistema e suporte longo:** Spring pronto (segurança, transações, Kafka), versões com suporte de anos, muita gente no mercado.
- **Python no banco:** dados, machine learning e automação. A JVM fica com o caminho do dinheiro. É a divisão do JobQuery: Python na análise, JVM no núcleo.
- **Cuidado:** o ganho de 4x não é "Java 4x mais rápido que Python". Veio da arquitetura toda (fila, 3 consumidores em paralelo, Postgres). A JVM ajuda no paralelismo; a decisão principal foi desacoplar.

## Pitch de 30 segundos

> Sou backend. Meu projeto principal é o JobQuery, um pipeline que coleta vagas de emprego.
> Comecei em Python. Ele repetia 90% do que coletava. Deixei a ingestão idempotente: rodar de novo não duplica.
> Depois refiz em Kotlin e Java, com Kafka e Postgres.
> Num teste de carga com 1 milhão de eventos, o tempo caiu de 197 para 53 segundos. Zero duplicados.
> E como o Kafka guarda o histórico, eu reprocessei 1,2 milhão de eventos sem gravar nenhuma linha repetida.

**In English (30 s):**
> I'm a backend engineer. My main project is JobQuery, a job-market data pipeline.
> I started in Python and made the ingestion idempotent, which removed 90% of duplicate records.
> Then I rebuilt it with Kotlin, Java, Kafka and PostgreSQL.
> In a synthetic load test with 1 million events, total time dropped from 197 to 53 seconds, with zero duplicates.
> And because Kafka keeps the history, I replayed 1.2 million events without writing a single duplicate row.

## Pitch de 2 minutos: a história em capítulos

**1. O problema.** Eu procurava emprego e lia vaga por vaga. Montei um coletor em Python para o portal da Gupy.

**2. O primeiro número.** O coletor lia 13.174 vagas, mas só 1.264 eram diferentes: 90% era repetição. Usei o **ID da vaga como chave** e o **upsert** (grava se é nova, atualiza se mudou). Resultado: **zero duplicados**. É o mesmo conceito do Pix: apertar duas vezes não cobra duas vezes.

**3. Mais rápido.** Troquei a estratégia de busca: filtro por estado mais uma "bola de neve" de palavras dos títulos. **Para ~1.250 vagas, o tempo caiu de 89,7 para 25,9 minutos (−71%) e os pedidos ao site, de 1.150 para 542 (−53%).** Com zero erros, porque tem pausa entre pedidos e um disjuntor que para depois de 5 falhas.

**4. A troca de stack.** Um script só faz uma coisa por vez. Separei em dois serviços:
- um **coletor em Kotlin**, que grava a vaga crua e publica um **evento no Kafka** só quando a vaga é nova ou mudou;
- um **processador em Java**, que lê esses eventos em paralelo, limpa os dados e grava no **Postgres**, sem duplicar.

**5. O teste de carga.** Gerei 1 milhão de eventos sintéticos, com 10% de duplicados de propósito.
- **Python + SQLite: 197 s. Kotlin + Kafka + Java + Postgres: 53 s (−73%, 4,2 vezes mais vazão).**
- Duplicados gravados: **zero** nos dois.

**6. O replay.** Zerei o "marcador de leitura" do Kafka e reprocessei o histórico inteiro: **1,2 milhão de eventos, 0 linhas novas**. Isso prova a idempotência de ponta a ponta.

**7. O que eu aprendi (o trade-off).**
- Em 10 mil eventos, as duas versões empatam. A troca só se paga com volume.
- A latência subiu no teste grande porque o produtor era mais rápido que o consumidor: virou fila. O próximo passo é mais partições e mais consumidores, e depois levar para a AWS.

## Mapa de impacto: onde cada fato vai
Regra: um fato sozinho não impressiona; **fato + decisão + lição** cria o efeito halo (quem ouve conclui que você também é organizado, honesto e curioso, e não só técnico).

| Fato | Headline | Sobre | Experiência (LinkedIn) | README (GitHub) | Entrevista |
|---|---|---|---|---|---|
| Java, Kotlin, Spring Boot, Kafka + AWS Certified | ✅ só os nomes | | | | |
| Tese: "pipelines que não duplicam, não caem e custam pouco" | | ✅ | | ✅ topo | ✅ abertura |
| "Eu nunca entendi por que banco usa Java, então refiz e medi" | | ✅ (1 frase) | | | ✅ gancho |
| −71% de tempo e −53% de pedidos na coleta | | ✅ | ✅ | ✅ | ✅ |
| −90% de duplicados (13.174 → 1.264) com idempotência | | | ✅ | ✅ | ✅ |
| 1 milhão de eventos: 197 s → 53 s (−73%), 0 duplicados (teste de carga) | | ✅ | ✅ | ✅ | ✅ |
| Replay de 1,2 milhão de eventos, 0 linhas novas | | | ✅ | ✅ | ✅ |
| 34 testes, CI verde, JWT | | | ✅ (1 linha) | ✅ selo do CI | se perguntarem |
| Empate em 10 mil eventos ("Kafka só compensa em volume") | | | | ✅ | ✅ história |
| "O 4x não é Java, é arquitetura" | | | | ✅ | ✅ história |
| Bug do Kafka perdendo o histórico | | | | ✅ notas | ✅ história |
| Postgres −43% de memória, mas a RAM livre não mudou | | | | ✅ notas | ✅ história |
| Latência p50 de 15,7 s, detalhes de heap, comandos | | | | ✅ só técnico | se perguntarem |

## Banco de histórias (formato: situação → o que fiz → resultado → lição)
Cada história mostra uma qualidade além da técnica. Ensaiar em voz alta, 45 s cada.

1. **"Medi antes de otimizar" (memória)**
   - Situação: o notebook ficava sem memória no teste de 1 milhão.
   - O que fiz: medi cada peça e ajustei Postgres (−43%) e Kafka (−13%).
   - Resultado: a memória livre do Windows **não mudou**. O gargalo real era a máquina virtual do Docker, que sozinha tirava 3,5 GB.
   - Lição: otimizar a peça errada não resolve; primeiro achar o gargalo. **Qualidade que transparece: método.**
2. **"O bug que eu achei medindo" (Kafka)**
   - Situação: vendia o replay do Kafka como vantagem.
   - O que fiz: ao medir o disco, vi que o volume do Kafka tinha 0 bytes; ele gravava numa pasta temporária.
   - Resultado: corrigido; o histórico agora sobrevive à recriação do contêiner.
   - Lição: a vantagem que você vende precisa ser testada. **Qualidade: rigor.**
3. **"O 4x não é Java" (honestidade)**
   - Situação: Kotlin + Kafka + Java + Postgres foi 4x mais rápido que Python + SQLite.
   - O que fiz: separei as causas: mudou a arquitetura (fila, 3 consumidores, Postgres), não só a linguagem.
   - Lição: não vender número que eu não consigo defender. **Qualidade: honestidade técnica.**
4. **"Kafka não é sempre melhor" (julgamento)**
   - Situação: com 10 mil eventos deu empate (7.267 × 6.654 eventos/s).
   - Lição: ferramenta tem custo; Kafka compensa em volume. Para um app pequeno, eu não usaria. **Qualidade: saber quando não usar.**
5. **"Por que banco usa Java" (curiosidade)**
   - Situação: eu não entendia a escolha dos bancos.
   - O que fiz: refiz o projeto na stack deles e medi (ver Contexto acima).
   - **Qualidade: curiosidade que vira ação.**

**Regra de manutenção:** todo bug, decisão ou medição nova entra aqui como história e no README como nota técnica. Número solto sem lição não entra no LinkedIn.

## Cada ferramenta: as 4 respostas

### Kotlin
- **O que é:** uma linguagem da JetBrains que roda na JVM (*Java Virtual Machine*, a "máquina" que executa Java). Faz a mesma coisa que Java, com menos código.
- **Por que usei:** no coletor, que tem muita regra pequena (ler a página, comparar hash). Ficou curto e legível. É a linguagem do C6 e do Nubank.
- **Trade-off:** ganhei código menor e mais seguro contra valor nulo. Em troca, tem menos gente que sabe Kotlin do que Java.
- **30 s:** "Kotlin é o Java com menos burocracia. Usei no coletor, que é cheio de regrinha. E como roda na mesma JVM, conversa com o Java sem atrito."
- **Analogia:** é o mesmo ônibus do Transcol, só que com catraca por aproximação. O caminho é o mesmo e você entra mais rápido.

### Spring Boot
- **O que é:** o *framework* (estrutura pronta) mais usado para backend em Java e Kotlin. Ele já vem com conexão ao banco, ao Kafka, servidor web e métricas.
- **Por que usei:** nos dois serviços. Eu escrevo só a regra de negócio, e o Spring liga o resto.
- **Trade-off:** ganhei velocidade e o padrão de mercado. Em troca, ele é pesado: ~3 s para subir e mais memória.
- **30 s:** "O Spring Boot é a cozinha montada: eu só cozinho. É o padrão dos bancos, então quem entra no time já sabe onde fica cada coisa."
- **Analogia:** o garçom de evento que chega e já encontra bandeja, copo e lista de mesas prontos. Ele só serve.

### Java
- **O que é:** a linguagem mais usada em backend de banco (59% das vagas de banco que eu analisei).
- **Por que usei:** no processador, a parte que mais trabalha: lê do Kafka, limpa e grava em lote.
- **Trade-off:** mais verboso que Kotlin e Python. Em troca, é estável, rápido e tem gente sobrando para manter.
- **30 s:** "Escrevi o processador em Java porque é a parte crítica, e Java é o que os bancos usam para a parte crítica."

### Kafka
- **O que é:** um sistema de **mensageria** (troca de mensagens entre sistemas) que funciona como um **log**: guarda cada evento em ordem, e cada consumidor tem um marcador de onde parou.
- **Por que usei:** para separar quem coleta de quem processa. O coletor só avisa "chegou vaga nova". E por guardar o histórico, deu para reprocessar tudo (o replay).
- **Trade-off:** ganhei desacoplamento e replay. Em troca, é mais um serviço para manter (~350 MB de RAM). O SQS da AWS é mais simples e gerenciado, mas apaga a mensagem depois de lida.
- **30 s:** "O Kafka é um caderno de pedidos que ninguém apaga. O coletor anota, o processador lê. Se eu mudar a regra, volto o marcador e releio o caderno."
- **Analogia:** a comanda do evento. O garçom anota, a cozinha lê na ordem. Se a cozinha errou, ela relê a comanda: o pedido não se perde.

### PostgreSQL
- **O que é:** banco de dados **relacional** (tabelas que se ligam), *open source*, muito usado em empresa.
- **Por que usei:** vários consumidores gravam ao mesmo tempo, coisa que o SQLite não aguenta. O `jsonb` guarda a vaga crua de um jeito consultável, e o `ON CONFLICT ... RETURNING` conta exatamente o que foi gravado.
- **Trade-off:** precisa de um servidor rodando (aqui, no Docker). O SQLite é só um arquivo.
- **30 s:** "Troquei o SQLite pelo Postgres porque passei a ter três consumidores gravando ao mesmo tempo. O SQLite deixa um de cada vez."
- **Analogia:** o SQLite é um caixa com uma fila só. O Postgres é o supermercado com vários caixas.

### Docker
- **O que é:** roda programas em **contêineres** (caixas isoladas com tudo de que o programa precisa).
- **Por que usei:** Kafka e Postgres sobem com um comando (`docker compose up`) e somem com outro. Eu ligo só quando uso.
- **Trade-off:** o Docker Desktop come memória no Windows (~2 GB). Por isso ele fica desligado fora do uso.
- **30 s:** "Com Docker, qualquer pessoa sobe meu ambiente com um comando, igual na minha máquina."
- **Analogia:** o servidor de Minecraft que você baixa pronto, com mapa e plugins, em vez de configurar tudo na mão.

### Testes automatizados (JUnit e pytest)
- **O que é:** código que testa código. **JUnit** é o padrão do Java e do Kotlin, **pytest** o do Python.
- **Por que usei:** para provar a regra mais importante: **o mesmo evento duas vezes grava uma linha só**. São 12 testes no Python, 12 unitários na JVM e 1 de integração contra o Postgres de verdade.
- **Trade-off:** dá trabalho escrever. Em troca, eu mudo o código sem medo de quebrar a idempotência.
- **30 s:** "Tenho teste que manda o mesmo evento duas vezes e confere que gravou uma. Se alguém quebrar isso, o teste avisa antes de ir para produção."

### Actuator / Micrometer (observabilidade)
- **O que é:** o **Actuator** expõe a saúde e as métricas do serviço Spring. O **Micrometer** é a biblioteca que conta as coisas (eventos processados, descartados, latência) no formato que Prometheus e CloudWatch entendem.
- **Por que usei:** para medir o teste de carga e saber se o processador está vivo (`/actuator/health`).
- **Trade-off:** ainda não tem painel nem alerta, só o número exposto. O painel vem com o CloudWatch, na fase da AWS.
- **30 s:** "O processador conta cada evento que processa e descarta. Foi assim que eu medi os 21 mil eventos por segundo."
- **Analogia:** o painel do Uber: quantas corridas, quanto tempo cada uma, e se o app está online.

## 10 perguntas prováveis de entrevista

1. **O que é idempotência?** Fazer a mesma operação duas vezes dá o mesmo resultado que fazer uma vez. No meu caso, a chave é o ID da vaga mais o hash da descrição, com upsert.
2. **Como você garantiu que não duplica com 3 consumidores em paralelo?** A mensagem no Kafka usa o ID da vaga como chave. Então a mesma vaga sempre cai na mesma partição e no mesmo consumidor. E o banco tem chave primária e `ON CONFLICT`.
3. **Por que Kafka e não SQS?** O Kafka guarda o histórico e deixa reprocessar (fiz o replay de 1,2 milhão). O SQS apaga depois de ler, mas é gerenciado pela AWS. Na nuvem, eu usaria SQS para a fila de trabalho.
4. **O que acontece se o processador cair no meio?** O Kafka guarda onde ele parou (o *offset*). Ele volta, relê o que faltou, e a idempotência impede duplicar o que já tinha sido gravado.
5. **Por que a latência ficou alta no teste de 1 milhão?** Porque virou fila: o produtor gerava mais rápido do que o consumidor gravava. O p50 foi de 0,5 s em 10 mil eventos. A solução é mais partições e mais consumidores.
6. **Por que dois serviços e não um?** Para desacoplar. A coleta depende do site (lenta, pode falhar), e o processamento depende do banco. Um não segura o outro.
7. **Bronze, prata e ouro?** O bronze é o dado cru, como chegou. A prata é limpa, uma linha por vaga. O ouro são os agregados para análise (a API de estatísticas). Se a regra muda, refaço a prata a partir do bronze.
8. **Seu número de 1 milhão é real?** É um teste de carga sintético, com ids falsos em cima de 1.308 vagas reais e 10% de duplicados de propósito. O dado real é menor: ~1.300 vagas no ES.
9. **O que você faria diferente?** Mediria o lag do consumidor num painel e colocaria CI. E levaria a coleta para Lambda + SQS na AWS, que é o próximo passo.
10. **Por que não Kubernetes?** São 2 serviços e uma pessoa. O Kubernetes resolve dezenas de serviços e times. Aqui, o docker compose basta. Saber quando não usar também é decisão de arquitetura.

## Tópicos de experiência para o LinkedIn

### Português (formato do Filipe: verbo + o quê + escala + "garantindo…" + número)
- Desenvolvo e mantenho um pipeline de dados orientado a eventos com **Kotlin, Java, Spring Boot, Kafka e PostgreSQL**, que coleta vagas de emprego do portal da Gupy e garante ingestão idempotente de ponta a ponta.
- Reduzi em **71%** o tempo de coleta (89,7 → 25,9 min) e em **53%** os pedidos ao portal (1.150 → 542) para ~1.250 vagas únicas, ao reestruturar a busca em filtros por estado e expansão automática de palavras-chave.
- Eliminei **90% dos registros duplicados** (13.174 vistos → 1.264 únicos) com chave natural e upsert, garantindo que reprocessamentos não gerem dados repetidos.
- Reduzi em **73%** o tempo de processamento (197 → 53 s) em teste de carga com **1 milhão de eventos sintéticos**, ao migrar de Python + SQLite para consumidores paralelos em Java com Kafka e PostgreSQL, com **zero duplicados gravados**.
- Validei a idempotência reprocessando **1,2 milhão de eventos** do histórico do Kafka (replay) sem gravar nenhuma linha repetida.
- Garanti a confiabilidade com **25 testes automatizados** (JUnit e pytest), incluindo integração com o PostgreSQL, e métricas de vazão e latência com Spring Actuator e Micrometer.

### English (Yudi's format: result verb + before → after + how)
- Cut processing time by **73%**, from 197 to 53 seconds, in a synthetic load test with **1 million events**, by moving from Python and SQLite to parallel Java consumers over Kafka and PostgreSQL, with zero duplicate rows.
- Validated end-to-end idempotency by replaying **1.2 million events** from Kafka's history with zero new rows written.
- Cut collection time by **71%** (89.7 → 25.9 min) and portal requests by **53%** (1,150 → 542) by redesigning the search into state filters plus snowball keyword expansion.
- Removed **90%** of duplicate records (13,174 seen → 1,264 unique) with idempotent ingestion using natural keys and upserts.
- Built event-driven services in **Kotlin and Java with Spring Boot**, with **25 automated tests** (JUnit, pytest) and throughput and latency metrics via Spring Actuator and Micrometer.
