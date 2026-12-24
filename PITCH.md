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

## Contexto de mercado: o que a Uber publica (lido em 21/12/2026)
Fonte: blog de engenharia da Uber. Números da Uber; a ligação com o JobQuery é minha.

**Agentes de IA (artigo "How Uber Evals 1 Million Agent Skill Invocations a Month", 23/11/2026)**
- Skills (arquivos SKILL.md que ensinam o agente a fazer uma tarefa): de 1 (out/2025) para mais de 5.000 (nov/2026); mais de 1 milhão de usos num mês. Não é "1 milhão de agentes treinados".
- As 5 dicas:
  1. **Medir antes e depois de cada mudança**: nem toda otimização funcionou. (JobQuery: −71% de tempo na coleta, medido.)
  2. **Ablação**: rodar com e sem a skill e comparar. Sem a skill de consulta ao banco: 6x mais erros, 31% mais tempo.
  3. **Código no lugar de IA quando o passo é fixo** (checagem determinística). (JobQuery: deduplicação por chave natural, não por IA.)
  4. **Especificação antes**: objetivo, saída esperada, o que é proibido.
  5. **Menos é mais**: instrução longa pode piorar o agente.
- Avaliam o **caminho** do agente (ferramentas certas, na ordem certa), não só o resultado.
- Limite: quase todos os números são de casos isolados. "70% dos PRs vêm de agentes" é de site de terceiros, sem confirmação; não usar.

**Kafka e dados (ligam direto com o JobQuery)**
- **uForwarder (fev/2026)**: um proxy que esconde a complexidade dos consumidores Kafka e entrega as mensagens aos serviços por gRPC. Problema que resolve: uma mensagem lenta travando a fila inteira (*head-of-line blocking*).
- **IngestionNext (dez/2025)**: o data lake saiu de lote para streaming (Kafka → Flink); o dado ficou fresco em minutos, não em horas. (É o caminho bronze em lote → fila do JobQuery.)

**Arquitetura (clássico, 2020)**
- **DOMA** (*Domain-Oriented Microservice Architecture*): com ~2.200 microsserviços críticos, achar a causa de um bug exigia passar por ~50 serviços de 12 times. Solução: agrupar serviços em **domínios** com **uma porta de entrada** (gateway) cada.
- **Lição para entrevista:** microsserviço demais também é problema; o JobQuery tem 2 serviços (coletor e processador) porque é o que a escala pede.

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

## Pitch longo: a história completa (para ensaiar e ter de onde puxar)
Regra: se esquecer uma parte, pule para o próximo capítulo. Cada capítulo funciona sozinho.

### 1. De onde veio o problema
Eu trabalho como garçom freelancer em eventos e, em paralelo, procuro uma vaga em tecnologia. Me candidatei a 207 vagas. Em 71% delas eu nunca recebi resposta. Eu passava horas lendo vaga por vaga, copiando para planilha, e não sabia nem dizer quantas vagas existiam de verdade.
Então pensei: se eu tratar a minha busca de emprego como um problema de dados, eu paro de chutar.

### 2. O primeiro coletor e a primeira surpresa
Escrevi um coletor em Python para o portal da Gupy, que é onde muitas empresas publicam vagas.
Quando olhei os números, levei um susto: o coletor tinha lido 13.174 vagas, mas só 1.264 eram diferentes. 90% era a mesma vaga aparecendo de novo em buscas diferentes.
Era como um garçom anotando o mesmo pedido dez vezes porque cada pessoa da mesa repetiu.

### 3. Idempotência: o conceito do Pix
A solução tem um nome difícil e uma ideia simples: idempotência. Rodar a mesma operação duas vezes dá o mesmo resultado que rodar uma vez.
É o que o Pix faz: se você aperta "pagar" duas vezes porque a internet travou, ele não cobra duas vezes.
No meu caso, usei o ID da vaga como chave natural e o upsert: se a vaga é nova, grava; se já existe, só atualiza. Resultado: zero duplicados, não importa quantas vezes o coletor rode.
E eu provei isso com testes automatizados: o mesmo dado entrando duas vezes tem que virar uma linha só.

### 4. Mais rápido e mais educado com o site
O portal só devolve 100 vagas por busca. Então eu mudei a estratégia: filtro por estado, e quando a busca enche, divido por cidade. E uma "bola de neve": as palavras dos títulos das vagas viram novas buscas.
Para juntar o mesmo volume, cerca de 1.250 vagas, o tempo caiu de 89,7 para 25,9 minutos, menos 71%. E os pedidos ao site caíram de 1.150 para 542, menos 53%.
Zero erros, porque o coletor faz uma pausa entre pedidos e tem um disjuntor: se der 5 erros seguidos, ele para sozinho em vez de ficar martelando o site.
Uma curiosidade: no Espírito Santo, nos últimos 200 pedidos, só 13 vagas eram novas. Ou seja, eu tinha chegado perto do total de vagas do estado, em torno de 1.300.

### 5. A pergunta que mudou o projeto: por que banco usa Java?
Eu quero trabalhar em banco ou fintech. E eu nunca tinha entendido por que quase toda vaga de backend de banco pede Java. Eu achava que era só código legado.
Pesquisei. Em parte é legado: os bancos se informatizaram com COBOL, e o Java virou padrão nas grandes empresas nos anos 2000. Mas bancos novos, como o C6, também escolhem a JVM, com Kotlin. Então tinha motivo técnico.
Três motivos: tipagem estática, que pega o erro antes de rodar; paralelismo de verdade; e um ecossistema maduro, como o Spring.
Em vez de só ler sobre isso, eu decidi refazer o meu projeto na stack deles e medir.

### 6. A nova arquitetura
Separei o script em duas partes que conversam por eventos:
- Um coletor em Kotlin, com Spring Boot. Ele guarda a vaga crua no Postgres, na camada bronze, e publica um evento no Kafka só quando a vaga é nova ou mudou.
- Um processador em Java, também com Spring Boot. Ele lê os eventos com 3 consumidores em paralelo, limpa os dados e grava na camada prata, sem duplicar.
- Por cima, uma API REST com login por token JWT, para consultar estatísticas por cidade e por modelo de trabalho.
Para explicar o Kafka eu uso o exemplo do restaurante: o garçom não leva o pedido até o cozinheiro e fica esperando. Ele pendura a comanda no trilho. A cozinha pega quando pode. Se entrar mais gente na cozinha, sai mais rápido. E a comanda fica registrada: dá para refazer o pedido depois.
O nome técnico disso é **comunicação assíncrona**: o coletor publica e segue em frente, sem esperar o processador gravar. Já a minha API é **síncrona**: quem pede fica esperando a resposta. Uso os dois, cada um onde faz sentido.

### 7. O teste de carga
Eu não tenho milhões de usuários, então fiz o que as empresas fazem antes de colocar sistema no ar: teste de carga.
Gerei 1 milhão de eventos sintéticos a partir das vagas reais, com 10% de duplicados de propósito, para testar a idempotência sob pressão.
Python com SQLite: 197 segundos. Kotlin, Kafka, Java e Postgres: 53 segundos. Menos 73% de tempo, mais de 4 vezes a vazão. Duplicados gravados: zero, nos dois.

### 7b. E quando o volume cresce? (5 e 10 milhões)
Fui além: 5 e 10 milhões de eventos, com o computador dedicado ao teste.
- 5 milhões: Python 778 s, JVM 484 s (menos 38%).
- 10 milhões: Python 1.610 s, JVM 1.289 s (menos 20%). Mais de 1 milhão de duplicados enviados de propósito. Gravados: zero.
A vantagem encolheu com a escala: o Python ficou estável em ~6 mil eventos por segundo, e a JVM caiu de 26 mil para 7,8 mil. Medi e descobri o porquê: o gargalo não era o Kafka nem o Java, era o upsert do Postgres, que fica mais caro conforme a tabela e o índice crescem. O próximo passo seria particionar a tabela ou gravar em lotes maiores.
Lição: o número de 1 milhão era verdadeiro, mas não contava a história inteira. Teste de carga serve para achar onde o sistema dobra.

### 8. O replay: a prova de ponta a ponta
O Kafka guarda o histórico de eventos. O SQS da AWS, por exemplo, apaga a mensagem depois de lida.
Então eu voltei o "marcador de leitura" do Kafka para o começo e reprocessei tudo: 1,2 milhão de eventos. Linhas novas gravadas: zero. Isso prova que o sistema inteiro é idempotente, não só uma parte.
Na prática, isso serve para quando a regra de negócio muda: eu reprocesso o histórico com a regra nova, sem bagunçar os dados.

### 9. O que eu aprendi com os números (honestidade técnica)
Com 10 mil eventos, as duas versões empataram: cerca de 7 mil eventos por segundo cada uma. O Kafka tem um custo. Ele só se paga com volume. Para um sistema pequeno, eu não usaria.
E o ganho de 4 vezes não quer dizer que Java é 4 vezes mais rápido que Python. Mudou a arquitetura toda: fila, paralelismo, Postgres. A JVM ajuda no paralelismo, mas a decisão principal foi desacoplar.
Eu meço a latência por percentil: o tempo entre o coletor publicar a vaga e ela estar gravada no Postgres. Com 100 mil eventos, deu **P50 de 1,7 s e P95 de 2,0 s**: 95% das vagas gravadas em até 2 segundos (teste de carga sintético). Olho o P95, e não a média, porque quem sente o sistema lento são os casos do fim da fila.
No teste de 1 milhão, a latência subiu: metade dos eventos esperou mais de 15 segundos. Não era lentidão: o gerador produzia mais rápido do que o banco gravava, e formou fila. O próximo passo seria mais partições e mais consumidores.

### 10. Medi antes de otimizar
Meu notebook ficava sem memória nos testes. Medi peça por peça e ajustei: o Postgres caiu 43% de memória, o Kafka 13%.
E a memória livre do Windows não mudou nada. O gargalo real era a máquina virtual do Docker, que sozinha segurava uns 3,5 GB e não devolvia.
A lição: otimizar a peça errada não resolve. Primeiro achar o gargalo. Depois limitei a memória dessa máquina virtual na configuração do sistema.

### 11. O bug que eu achei medindo
Enquanto media o disco, vi que o volume do Kafka estava com zero bytes. Ele gravava numa pasta temporária do contêiner. Se o contêiner fosse recriado, o histórico sumia. E o histórico era justamente a vantagem que eu estava vendendo, o replay.
Corrigi apontando os dados do Kafka para o volume, e conferi que ele sobrevive à recriação.
A lição: a vantagem que você vende precisa ser testada.

### 12. Qualidade e entrega
34 testes automatizados: Python, Kotlin, Java e integração com Postgres, incluindo segurança: sem token, token vencido ou adulterado, a API recusa.
CI no GitHub Actions: os testes rodam a cada envio, e passou de primeira.
Usei IA como ferramenta para escrever código, mas tudo passa por checagem determinística: testes que dão sempre o mesmo resultado. A IA sugere; o teste aprova.

### 13. A nuvem e a certificação
A parte da AWS já está escrita como código, com AWS SAM: uma Lambda agendada pelo EventBridge, fila SQS com fila de falhas, bucket S3 para o bronze, alarme no CloudWatch avisando por e-mail, e permissões IAM só com o necessário.
Uma escolha que vem da prova: a Lambda tem limite de 15 minutos, e um estado inteiro não cabe nisso. Por isso o trabalho é dividido em mensagens numa fila. O limite da ferramenta definiu a arquitetura.
Estou estudando para a AWS Cloud Practitioner, e cada bloco da prova vira uma peça do projeto.

### 14. Fechamento
No fim, eu comecei querendo saber quantas vagas existiam, e terminei com um pipeline orientado a eventos, idempotente de ponta a ponta, testado com 1 milhão de eventos e pronto para subir na nuvem.
O que mais me marcou não foi a ferramenta. Foi aprender a medir antes de afirmar, e a explicar por que eu escolhi cada coisa.

**Se perguntarem "por que você?":** porque eu não só uso a ferramenta; eu sei quando ela compensa, meço o resultado e conto a verdade sobre o número.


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
- Garanti a confiabilidade com **25 testes automatizados** (JUnit e pytest), incluindo integração com o PostgreSQL, e métricas de vazão e latência por percentil (P50 e P95; 95% das vagas gravadas em até 2 s no teste de 100 mil eventos sintéticos) com Spring Actuator e Micrometer.

### English (Yudi's format: result verb + before → after + how)
- Cut processing time by **73%**, from 197 to 53 seconds, in a synthetic load test with **1 million events**, by moving from Python and SQLite to parallel Java consumers over Kafka and PostgreSQL, with zero duplicate rows.
- Validated end-to-end idempotency by replaying **1.2 million events** from Kafka's history with zero new rows written.
- Cut collection time by **71%** (89.7 → 25.9 min) and portal requests by **53%** (1,150 → 542) by redesigning the search into state filters plus snowball keyword expansion.
- Removed **90%** of duplicate records (13,174 seen → 1,264 unique) with idempotent ingestion using natural keys and upserts.
- Built event-driven services in **Kotlin and Java with Spring Boot**, with **25 automated tests** (JUnit, pytest) and throughput and percentile latency metrics (P50/P95; 95% of events stored within 2 s in a 100k synthetic load test) via Spring Actuator and Micrometer.
