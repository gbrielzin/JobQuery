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
- [ ] **2. Bronze no Amazon S3** (75% AWS): cada varredura grava o JSON cru no S3, separado por estado e dia (🎓 S3 × EBS × EFS).
  Frase: *"Construir data lake em camadas (bronze/prata/ouro) no Amazon S3."*
- [ ] **3. Coletor serverless:** AWS Lambda agendada pelo Amazon EventBridge (🎓 Lambda, serverless). O limite de 15 min da Lambda obriga a quebrar o trabalho em partes, e isso leva ao item 4.
  Frase: *"Desenvolver aplicações serverless orientadas a eventos na AWS."*
- [ ] **4. Fila Amazon SQS** (74% mensageria): a fila da bola de neve vira SQS, com vários consumidores em paralelo e uma fila para as mensagens que falharam (DLQ) (🎓 SQS × SNS).
  Frase: *"Utilizar mensageria para desacoplar componentes e construir soluções resilientes, pensadas para falhas."*
  Antes × depois: tempo da varredura de um estado, em sequência × em paralelo.
- [ ] **5. Observabilidade no Amazon CloudWatch** (69%): métricas de pedidos, erros e vagas novas, logs e um alarme que manda e-mail pelo SNS (🎓 CloudWatch × CloudTrail, SNS).
  Frase: *"Garantir a observabilidade e realizar o monitoramento dos sistemas em produção."*
- [ ] **6. IAM com menor privilégio:** uma role para a Lambda que só lê e grava o que precisa (🎓 domínio 2).
  Frase: *"Aplicar boas práticas de segurança (princípio do menor privilégio)."*
- [ ] **7. Infraestrutura como código** com AWS SAM/CloudFormation: a infraestrutura inteira sobe com um comando (🎓 CloudFormation).
  Frase: *"Provisionar infraestrutura como código, de forma reprodutível."*

## P2. Dados e API
- [ ] **8. Camada prata em PostgreSQL** (46% SQL): a vaga crua vira tabela limpa (empresa, cidade, tipo, modelo, salário quando houver).
  Frase: *"Modelar e otimizar bancos de dados relacionais (PostgreSQL)."*
- [ ] **9. API REST** (62%) com FastAPI, servindo os agregados, com autenticação JWT.
  Frase: *"Implementar APIs REST com autenticação e autorização (JWT)."*
- [ ] **10. CI/CD no GitHub Actions** (55%): os testes rodam a cada push. Depende da decisão de subir o projeto para o GitHub.
  Frase: *"Manter pipelines de CI/CD."*

## P3. A linguagem dos bancos
- [ ] **11b. Kotlin + Spring Boot** (adicionado em 20/12, está na headline): a API do item 9 reescrita em Kotlin.
  Frase: *"Desenvolver serviços em Kotlin com Spring Boot."*
- [ ] **11. Java + Spring Boot** (59%): reescrever o consumidor da fila SQS em Java.
  Frase: *"Desenvolver e manter aplicações em Java com Spring Boot."*

## P4. Conhecer, não dominar (1 fim de semana cada; no README, explicar por que não foi para produção)
- [ ] **12. Kubernetes local** (kind) rodando o consumidor. Frase pronta: *"Não usei em produção porque é um serviço só; Kubernetes faz sentido com muitos serviços e times."*
- [ ] **13. Kafka de verdade** (promovido em 20/12, está na headline): cada vaga nova vira evento; consumidores de alerta e de análise; reprocessar o bronze relendo o histórico (o SQS apaga a mensagem, o Kafka guarda). Comparar com o SQS no README.

## Já feito (19 e 20/12)
- [x] Idempotência por chave natural (ID da vaga, link) e upsert
- [x] Rate limiting e circuit breaker (parada depois de 5 erros seguidos)
- [x] Arquitetura medalhão: bronze implementado
- [x] Log de auditoria por pedido (tabela `buscas`)
- [x] Antes × depois da coleta: −71% de tempo e −53% de pedidos para ~1.250 vagas únicas
