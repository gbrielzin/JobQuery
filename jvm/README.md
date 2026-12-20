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
| 1 milhão de eventos (com `.wslconfig`, 20/12 07h) | Kotlin + Kafka + Java + Postgres | 44,3 s | 26.436 eventos/s | 0 |
| **5 milhões de eventos** | Python + SQLite (antes) | **778,2 s** | 6.425 eventos/s | 0 |
| **5 milhões de eventos** | Kotlin + Kafka + Java + Postgres | **484,0 s (−38%)** | 10.515 eventos/s | **0** |
| **10 milhões de eventos** | Python + SQLite (antes) | **1.610,2 s** | 6.210 eventos/s | 0 |
| **10 milhões de eventos** | Kotlin + Kafka + Java + Postgres | **1.288,8 s (−20%)** | 7.819 eventos/s | **0** |
| **Replay de 1,21 milhão** (reler o histórico inteiro do Kafka) | JVM | 31,9 s | 37.919 eventos/s | **0 linhas novas** |

**Como ler, sem enganar ninguém:**
- Em 1 milhão de eventos, a JVM levou **−73% de tempo** e teve **4,2 vezes mais vazão**. O tempo total da JVM inclui subir o Java e produzir os eventos. A vazão é medida no consumidor.
- Os dois lados têm **0 duplicados gravados**. A troca **não** trouxe a idempotência, que já existia no Python. O que ela trouxe foi paralelismo, desacoplamento e replay.
- **Em 10 mil eventos as duas stacks empatam** (6.654 × 7.267 eventos/s). Só com volume grande a JVM se paga.
- **A vantagem da JVM encolhe com a escala:** −73% em 1 milhão, −38% em 5 milhões, −20% em 10 milhões. O Python + SQLite fica estável (~6 mil eventos/s, grava num arquivo local, sem rede). A JVM cai de 26 mil para 7,8 mil eventos/s porque **o gargalo é o Postgres**: o upsert fica mais caro conforme a tabela e o índice crescem (9 milhões de linhas). O Kafka não é o gargalo. Próximo passo medido: particionar a prata ou gravar em lote maior, e mais consumidores.
- **Cuidado com o 1 milhão:** o Python de 1 milhão (197 s, 5.074 eventos/s) foi medido com pouca RAM livre; com mais RAM, o Python fez ~6,2–6,4 mil eventos/s em 5 e 10 milhões. A comparação mais justa é a de 5 e 10 milhões, nas mesmas condições.
- **Zero duplicados gravados em todas as escalas** (até 1.000.146 duplicados enviados de propósito no teste de 10 milhões).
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

## Memória (medido em 20/12/2026, notebook com 16 GB)

**O problema:** no teste de 1 milhão de eventos a RAM livre do Windows chegou a ~0,1–0,3 GB. Para testar 5 ou 10 milhões, é preciso saber quem come a memória.

### Medição: quem usa quanto (pico durante 1 milhão de eventos, amostra a cada ~3 s)

| Peça | Antes dos ajustes | Depois dos ajustes | Mudança |
|---|---|---|---|
| **VM do Docker (vmmem/WSL)** | **3.924 MB** | **3.673 MB** | −6% |
| Kafka (contêiner) | 549 MB | 476 MB | −13% |
| PostgreSQL (contêiner) | 599 MB | 342 MB | **−43%** |
| JVMs (processador + gerador) | 719 MB | 807 MB | +12% (ruído ou GC serial) |
| RAM livre do Windows (mínimo) | 268 MB | 250 MB | **igual** |
| Vazão | 24.868 eventos/s (46,6 s) | 19.658 eventos/s (58,3 s) | −21% |
| Duplicados gravados | 0 | 0 | = |

Detalhes: `resultados_carga.csv`, linhas "memória: antes/depois dos ajustes".

**Leitura honesta:**
- Os contêineres caíram de ~1.150 para ~820 MB (−29%), mas **a RAM livre do Windows não mudou**. O motivo: **a VM do Docker (WSL) é o maior consumidor (~3,7–3,9 GB) e não devolve memória ao Windows** quando os contêineres usam menos. Só ligar o Docker Desktop derrubou a RAM livre de 5,0 para 1,5 GB, antes de qualquer teste.
- A vazão caiu 21%. Mudaram várias coisas de uma vez (heap do Kafka, limites dos contêineres, Postgres enxuto, GC serial no processador), então **não dá para dizer qual delas custou a vazão**. Foi uma rodada de cada lado; uma rodada não é amostra.

### Ajustes aplicados (ficaram no `docker-compose.yml`)
- Kafka: heap `-Xmx384m` → `-Xmx256m`, segmentos de 128 MB, `mem_limit: 640m`.
- **Correção de bug:** `KAFKA_LOG_DIRS=/var/lib/kafka/data`. Antes, o Kafka gravava no `/tmp` do contêiner e o volume `kafka_data` ficava vazio (0 B): o histórico do tópico se perdia quando o contêiner era recriado.
- Postgres: `shared_buffers=64MB`, `work_mem=4MB`, `max_connections=30`, `mem_limit: 384m`.
- Opcional, **não é o padrão**: JVM do processador com `-XX:+UseSerialGC -XX:MaxMetaspaceSize=128m -XX:ReservedCodeCacheSize=64m -Xss512k`. O gerador aceita a variável `JOBQUERY_GERADOR_OPTS`.
- O gerador de carga **já era em fluxo** (a vaga k é recriada quando precisa, não fica uma lista de 1 milhão na memória), então não havia ganho ali.

### Efeito do `.wslconfig` (medido em 20/12, 07h)
Arquivo `C:\Users\WIN\.wslconfig` com `memory=8GB`, `swap=8GB`, `autoMemoryReclaim=dropCache` (autorizado pelo Gabriel).

| | Antes (04h–05h) | Depois (07h–08h) |
|---|---|---|
| RAM livre mínima no teste de 1 milhão (JVM) | 0,25–0,4 GB | **2,28 GB** |
| RAM livre mínima no teste de 10 milhões (JVM) | não rodou | **3,72 GB** |
| VM do Docker parada (só Kafka + Postgres no ar) | — | 2,6 GB |
| Vazão em 1 milhão | 19.658–21.081 eventos/s | 26.436 eventos/s |

**Leitura honesta:** mudaram duas coisas juntas. Além do `.wslconfig`, foram fechados Roblox, Discord e ChatGPT (~1,2 GB). Então não dá para atribuir os ~2 GB a mais só ao `.wslconfig`. Também foram apagadas as linhas sintéticas antigas do Postgres (796 MB → 11 MB) antes de cada escala. A trava de memória (`carga.py` para o teste abaixo de 300 MB livres) **não disparou** em nenhuma rodada.

### Plano para 5 e 10 milhões (rodado em 20/12; ver Números)
1. **Limitar a VM do Docker** (o ajuste que mais pesa). Criar `C:\Users\<você>\.wslconfig` com:
   ```ini
   [wsl2]
   memory=3GB
   [experimental]
   autoMemoryReclaim=dropCache
   ```
   e rodar `wsl --shutdown`. **É configuração do sistema: o Gabriel decide e aplica.** Estimativa (não medida): devolve ~1 GB ao Windows.
2. **Fechar o que não é do teste** (navegador, outros contêineres) e medir a RAM livre antes de começar.
3. **Limpar as linhas sintéticas antes de cada escala**: o volume do Postgres já tem 1,5 GB, quase tudo sintético (`DELETE FROM prata_vagas WHERE sintetica; DELETE FROM bronze_vagas WHERE (payload->>'_sintetica')::boolean; VACUUM FULL;`).
4. **Disco do Kafka:** 1 milhão de eventos sem descrição ocupa centenas de MB; 10 milhões, alguns GB. Com o volume agora certo, baixar a retenção para o teste (`KAFKA_LOG_RETENTION_HOURS: 6`).
5. Rodar com a amostragem de memória ao lado e **parar se a RAM livre ficar abaixo de 300 MB**:
   ```powershell
   py -3 carga.py 5000000
   py -3 carga.py 10000000
   ```
   Estimativa (proporcional ao 1 milhão, não medida): ~4–5 min para 5 milhões e ~8–10 min para 10 milhões, com o Postgres crescendo ~1,5 GB a cada 2–3 milhões de linhas.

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
