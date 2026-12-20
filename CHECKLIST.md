# Checklist JobQuery: construir o que os bancos pedem, falando como eles falam

## Perfil-alvo (decisão do Gabriel, 20/12/2026)
**Headline (inglês, padrão de mercado, sem contexto):** `Backend Engineer | Java | Kotlin | Spring Boot | Kafka | AWS Certified`
- AWS aparece só como **AWS Certified** (a certificação prova os serviços; ninguém lista Lambda/SQS no título).
- Base: Yudi Ganeko (formato dos tópicos: verbo + número + como), Filipe Suhett (ES → fintech, Cloud Practitioner), 10 headlines de backend do Itaú (20/12).
- Cada ferramenta da headline só entra no perfil real quando o item do checklist correspondente estiver feito.

**Base:** 99 vagas de backend de bancos e fintechs (estudo de 18/12/2026, `analises/2026-12-18_stack_backend`). O BTG tem 47 delas, então ele puxa o resultado.
**Regra:** cada item fecha com **antes × depois medido** (registrado no README) e com a **frase no idioma da vaga** para o currículo e a entrevista.
**Prioridade:** a prova da AWS vem primeiro. Cada peça da AWS é feita **depois de estudar o bloco** correspondente da prova (a teoria vira prática).

Legenda: % = quanto aparece nas vagas de banco · 🎓 = bloco da prova CLF-C02 · 👤 = só o Gabriel faz (login, cartão)

## P0. Pré-requisitos
- [ ] 👤 Criar a conta AWS, ligar **MFA no root** e criar um **usuário IAM** para o dia a dia (🎓 IAM, root, MFA)
- [ ] 👤 **Alarme de gasto no AWS Budgets** (US$ 1) **antes** de qualquer serviço (🎓 domínio 4)

## P1. Núcleo AWS (a prova + os 4 itens mais pedidos)
- [x] **1. Testes automatizados** (72%): pytest para a idempotência, o status e o parser. **Feito em 20/12: 0 → 12 testes, todos passando em 0,4 s.**
  Frase: *"Escrever testes automatizados (unitários e de integração), garantindo a qualidade e a confiabilidade."*
- [~] **2. Bronze no Amazon S3** (75% AWS): cada varredura grava o JSON cru no S3, separado por estado e dia (🎓 S3 × EBS × EFS). **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Construir data lake em camadas (bronze/prata/ouro) no Amazon S3."*
- [~] **3. Coletor serverless:** AWS Lambda agendada pelo Amazon EventBridge (🎓 Lambda, serverless). O limite de 15 min da Lambda obriga a quebrar o trabalho em partes, e isso leva ao item 4. **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Desenvolver aplicações serverless orientadas a eventos na AWS."*
- [~] **4. Fila Amazon SQS** (74% mensageria): a fila da bola de neve vira SQS, com vários consumidores em paralelo e uma fila para as mensagens que falharam (DLQ) (🎓 SQS × SNS). **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Utilizar mensageria para desacoplar componentes e construir soluções resilientes, pensadas para falhas."*
  Antes × depois: tempo da varredura de um estado, em sequência × em paralelo.
- [~] **5. Observabilidade no Amazon CloudWatch** (69%): métricas de pedidos, erros e vagas novas, logs e um alarme que manda e-mail pelo SNS (🎓 CloudWatch × CloudTrail, SNS). **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Garantir a observabilidade e realizar o monitoramento dos sistemas em produção."*
- [~] **6. IAM com menor privilégio:** uma role para a Lambda que só lê e grava o que precisa (🎓 domínio 2). **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Aplicar boas práticas de segurança (princípio do menor privilégio)."*
- [~] **7. Infraestrutura como código** com AWS SAM/CloudFormation: a infraestrutura inteira sobe com um comando (🎓 CloudFormation). **(template pronto em `aws/`, falta deploy: precisa da conta)**
  Frase: *"Provisionar infraestrutura como código, de forma reprodutível."*

## P2. Dados e API
- [x] **8. Camada prata em PostgreSQL** **(feito em 20/12, branch `stack-jvm`: bronze em jsonb + prata com upsert idempotente; 1.308 vagas reais; teste de integração)** (46% SQL): a vaga crua vira tabela limpa (empresa, cidade, tipo, modelo, salário quando houver).
  Frase: *"Modelar e otimizar bancos de dados relacionais (PostgreSQL)."*
- [x] **9. API REST** (62%): **feita em 20/12 em Java + Spring Boot** (`/api/stats/por-cidade`, `/api/stats/por-modelo`, `/api/vagas`) **com autenticação JWT (Spring Security, HS256, segredo por variável de ambiente; 5 testes: sem token, token vencido e token adulterado → 401).**
  Frase: *"Implementar APIs REST com autenticação e autorização (JWT)."*
- [~] **10. CI/CD no GitHub Actions** (55%): **pronto localmente, falta publicar no GitHub** (20/12: `.github/workflows/ci.yml` com 3 jobs: pytest, `gradle build` com os testes unitários de Kotlin e Java, e o teste de integração contra um Postgres de serviço). Roda a cada push e pull request assim que o repositório subir.
  Frase: *"Manter pipelines de CI/CD."*

## P3. A linguagem dos bancos
- [x] **11b. Kotlin + Spring Boot** **(feito em 20/12: o coletor foi reescrito em Kotlin, nos modos seed, live e loadtest; 7 testes)**. A API ficou em Java.
  Frase: *"Desenvolver serviços em Kotlin com Spring Boot."*
- [x] **11. Java + Spring Boot** (59%) **(feito em 20/12: o processador consome do Kafka em lote com 3 consumidores e grava a prata; 5 testes unitários + 1 de integração)**. Quando o SQS chegar (item 4), o consumidor ganha a fonte SQS.
  Frase: *"Desenvolver e manter aplicações em Java com Spring Boot."*

## P4. Conhecer, não dominar (1 fim de semana cada; no README, explicar por que não foi para produção)
- [ ] **12. Kubernetes local** (kind) rodando o consumidor. Frase pronta: *"Não usei em produção porque é um serviço só; Kubernetes faz sentido com muitos serviços e times."*
- [x] **13. Kafka de verdade** **(feito em 20/12: tópico `vagas.eventos` com 3 partições; replay de 1,21 milhão de eventos com 0 linhas novas; falta o consumidor de alertas)** (promovido em 20/12, está na headline): cada vaga nova vira evento; consumidores de alerta e de análise; reprocessar o bronze relendo o histórico (o SQS apaga a mensagem, o Kafka guarda). Comparar com o SQS no README.

## Já feito (19 e 20/12)
- [x] **Teste de carga sintético (20/12, `jvm/resultados_carga.csv`):** 1 milhão de eventos em 53 s com a JVM, contra 197 s no Python + SQLite (−73% de tempo, 21.081 × 5.074 eventos/s), 0 duplicados gravados nos dois. Em 10 mil eventos, empate. **5 milhões:** 484 s × 778 s (−38%). **10 milhões:** 1.289 s × 1.610 s (−20%), 0 duplicados gravados (1 milhão de duplicados enviados de propósito). A vantagem encolhe com a escala: o gargalo é o Postgres.
- [x] **Testes:** 12 pytest + 17 unitários na JVM (7 Kotlin + 10 Java, 5 deles de segurança) + 1 de integração com o Postgres = 30
- [x] Pitch ensaiável e tópicos do LinkedIn em `PITCH.md`
- [x] Idempotência por chave natural (ID da vaga, link) e upsert
- [x] Rate limiting e circuit breaker (parada depois de 5 erros seguidos)
- [x] Arquitetura medalhão: bronze implementado
- [x] Log de auditoria por pedido (tabela `buscas`)
- [x] Antes × depois da coleta: −71% de tempo e −53% de pedidos para ~1.250 vagas únicas
