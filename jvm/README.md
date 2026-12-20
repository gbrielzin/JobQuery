# JobQuery na JVM: Kotlin + Java + Kafka + PostgreSQL

A mesma ideia do coletor Python (`radar/varredura.py`), agora quebrada em dois serviços ligados por eventos.
O código Python continua no projeto como a versão de **antes**, para comparar.

## Arquitetura

```mermaid
flowchart LR
    G[Portal Gupy] -->|HTML + __NEXT_DATA__| C[collector-kotlin<br/>Kotlin + Spring Boot]
    S[(bronze_gupy.db<br/>SQLite antigo)] -->|modo seed| C
    C -->|upsert idempotente| B[(Postgres<br/>bronze_vagas jsonb)]
    C -->|só vaga nova ou alterada| K{{Kafka<br/>vagas.eventos}}
    K --> P[processor-java<br/>Java + Spring Kafka]
    P -->|dedup id+hash| PR[(Postgres<br/>prata_vagas)]
    PR --> API[API REST<br/>/api/stats, /api/vagas]
    P --> M[Actuator / Micrometer<br/>métricas]
```

- **collector-kotlin** tem 3 modos:
  - `seed`: lê as 1.308 vagas reais do ES do SQLite antigo.
  - `live`: coleta no portal, com 2 s de pausa e um disjuntor que para depois de 5 erros seguidos.
  - `loadtest`: gera eventos sintéticos.
- **processor-java** consome em lote, com 3 consumidores em paralelo (um por partição). Ele limpa a vaga (camada prata), grava sem duplicar e expõe a API e as métricas.

## Números (20/12/2026, notebook com 16 GB e ~1 GB de RAM livre)

Todos são **teste de carga sintético**: ids falsos em cima das vagas reais, com ~10% de duplicados de propósito. Os detalhes estão em `resultados_carga.csv`.

| Volume | Stack | Tempo total | Vazão | Duplicados gravados |
|---|---|---|---|---|
| 100 mil eventos | Python + SQLite (antes) | 15,9 s | 6.294 eventos/s | 0 |
| 100 mil eventos | Kotlin + Kafka + Java + Postgres | 11,3 s | 19.077 eventos/s | 0 |
| **1 milhão de eventos** | Python + SQLite (antes) | **197,1 s** | 5.074 eventos/s | 0 |
| **1 milhão de eventos** | Kotlin + Kafka + Java + Postgres | **53,0 s** | **21.081 eventos/s** | **0** |
| **Replay de 1,21 milhão** (reler o histórico inteiro do Kafka) | JVM | 31,9 s | 37.919 eventos/s | **0 linhas novas** |

**Como ler, sem enganar ninguém:**
- Em 1 milhão de eventos, a JVM levou **−73% de tempo** e teve **4,2 vezes mais vazão**. O tempo total da JVM inclui subir o Java e produzir os eventos. A vazão é medida no consumidor.
- Os dois lados têm **0 duplicados gravados**. A troca **não** trouxe a idempotência, que já existia no Python. O que ela trouxe foi paralelismo, desacoplamento e replay.
- **Em 10 mil eventos as duas stacks empatam** (6.654 × 7.267 eventos/s). Só com volume grande a JVM se paga.
- A **latência** no teste de 1 milhão (p50 de 15,7 s, p95 de 26,7 s) é **fila**: o produtor gera mais rápido do que o consumidor grava. Em 10 mil eventos, o p50 é de 0,5 s. Para baixar, o caminho é mais partições e mais consumidores.
- **Dados reais:**
  - o `seed` levou as 1.308 vagas para a prata, e a segunda rodada publicou 0;
  - o modo `live` fez 14 pedidos ao portal e trouxe 165 vagas, todas já conhecidas e sem mudança, então 0 eventos foram publicados.

## Como rodar

```powershell
cd jvm
gradle --no-daemon build          # compila e roda os 17 testes unitários
docker compose up -d              # Kafka + Postgres (Postgres na porta 5433)
docker exec jobquery-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic vagas.eventos --partitions 3 --replication-factor 1

# terminal 1: o processador (API em http://localhost:8081)
# a senha da API vem de variável de ambiente (nunca do código); sem ela, a API gera uma temporária e mostra no log
$env:JOBQUERY_API_PASSWORD = "<escolha-uma-senha-local>"
java -Xmx256m -jar processor-java/build/libs/processor-java.jar

# terminal 2: o coletor
cd collector-kotlin
java -Xmx256m -jar build/libs/collector-kotlin.jar --jobquery.modo=seed
java -Xmx256m -jar build/libs/collector-kotlin.jar --jobquery.modo=live --jobquery.live.max-pedidos=15

# teste de carga (com o processador no ar; use a mesma JOBQUERY_API_PASSWORD do terminal 1)
cd ..
py -3 carga.py 10000 100000 1000000      # JVM
py -3 carga.py --so-python 100000        # linha de base Python+SQLite

# teste de integração contra o Postgres
$env:JOBQUERY_PG="1"; gradle --no-daemon :processor-java:test

# desligar (regra: liga quando usa)
docker compose down; docker desktop stop
```

API: `GET /api/stats/por-cidade`, `/api/stats/por-modelo`, `/api/vagas?cidade=Vitória`, `/api/carga/resumo`. Métricas: `/actuator/metrics/jobquery.eventos.processados`, `/actuator/prometheus`.

### Autenticação (JWT)
Tudo exige token, menos `GET /actuator/health` e `POST /api/auth/token`.

```powershell
$t = (Invoke-RestMethod -Method Post http://localhost:8081/api/auth/token -ContentType "application/json" `
      -Body '{"usuario":"dev","senha":"<a mesma senha>"}').access_token
Invoke-RestMethod http://localhost:8081/api/stats/por-cidade -Headers @{Authorization = "Bearer $t"}
```

| Variável | Para quê | Padrão |
|---|---|---|
| `JOBQUERY_JWT_SECRET` | segredo HMAC que assina o token (HS256, 32+ caracteres) | um segredo **só de desenvolvimento**, escrito no `application.yml`. Em qualquer ambiente fora do notebook, defina o seu |
| `JOBQUERY_API_USER` | usuário de dev | `dev` |
| `JOBQUERY_API_PASSWORD` | senha de dev | nenhuma: a API gera uma aleatória a cada subida e mostra no log |
| `JOBQUERY_JWT_TTL` | validade do token em segundos | `3600` |

**Trade-off:** JWT assinado com segredo compartilhado (HS256) é simples e não precisa de servidor de login. O preço é que quem tem o segredo pode emitir token, e não dá para revogar um token antes de vencer (por isso a validade curta). Num banco, o normal é OAuth2 com um servidor de identidade e chaves assimétricas (RS256); a API já está montada como *resource server*, então trocar o decodificador é a única mudança.

Testes (`SegurancaApiTest`, 5): sem token → 401; login certo → token → 200; senha errada → 401; token vencido → 401; token adulterado → 401.
As estatísticas ignoram as linhas sintéticas (coluna `sintetica`).

## Trade-offs (as escolhas e o que custaram)

**Kotlin × Java × Python**
- **Python** foi ótimo para começar rápido e coletar. Mas um processo só faz uma coisa por vez.
- **Kotlin** ficou no coletor: é menos código que Java e é a linguagem do C6 e do Nubank.
- **Java** ficou no processador: é a linguagem que mais aparece nas vagas de banco (59%).
- Os dois rodam na mesma JVM. O custo: o Java demora ~3 s para subir e usa mais memória.

**Kafka × SQS**
- O Kafka **guarda o histórico**. Deu para reler 1,2 milhão de eventos e conferir que nada duplicou (o replay).
- O SQS **apaga a mensagem depois de lida**. Mas é **gerenciado pela AWS**: não tem servidor para cuidar.
- Na fase 5 (AWS), a fila de trabalho da coleta vai para o SQS. O Kafka fica onde o replay importa.
- O custo do Kafka: mais um serviço para manter, e ele usa ~350 MB de RAM só no notebook.

**Postgres × SQLite**
- O SQLite é um arquivo e aguenta um escritor por vez.
- O Postgres aguenta **vários consumidores gravando ao mesmo tempo**, tem `jsonb` (JSON consultável) e `ON CONFLICT ... RETURNING`, que conta exatamente o que foi gravado.
- O custo: precisa de um servidor (aqui, o Docker).

**Bronze em jsonb**
- A vaga crua fica guardada inteira.
- Se a regra da prata mudar amanhã, dá para refazer a prata sem coletar de novo.

**Por que não Kubernetes**
- São 2 serviços e uma pessoa.
- O Kubernetes faz sentido com dezenas de serviços e vários times. Aqui, o docker compose resolve.

## O que ficou de fora

- **CI no GitHub Actions** (item 10): o projeto ainda não está no GitHub.
- **AWS** (fase 5): espera a conta AWS do Gabriel.
- **Lag do consumidor:** foi medido indiretamente (tempo até consumir tudo). Não tem painel.
