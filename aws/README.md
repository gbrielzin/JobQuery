# JobQuery na AWS (fase 5): template pronto, falta o deploy

**Estado em 20/12/2026:** o template (`template.yaml`) e o código das Lambdas (`coletor/`) estão prontos e testados localmente (4 testes em `tests/test_aws_coletor.py`). **Nada foi criado na AWS**: falta a conta. O YAML foi validado só na sintaxe (sem `sam validate`/`cfn-lint`, que não estão instalados).

## Arquitetura

```mermaid
flowchart LR
  EB[EventBridge<br/>1x por dia, 03:00] --> AG[Lambda agendador]
  AG -->|1 mensagem por termo × estado| Q[SQS fila de buscas]
  Q -->|até 2 ao mesmo tempo| CO[Lambda coletor]
  CO -->|JSON cru| S3[(S3 bronze<br/>estado=/dia=/termo.json)]
  Q -. falhou 3x .-> DLQ[SQS DLQ]
  CO -. erros .-> CW[CloudWatch alarmes]
  DLQ -.-> CW
  CW --> SNS[SNS e-mail]
```

## Cada recurso e o bloco da prova (CLF-C02)

| Recurso | O que faz aqui | Bloco da prova |
|---|---|---|
| Lambda (agendador e coletor) | roda o código sem servidor ligado; cobra por execução | Domínio 3: computação, serverless |
| EventBridge Scheduler | o "despertador" diário | Domínio 3: integração de aplicações |
| SQS + DLQ | fila entre quem pede e quem coleta; a DLQ guarda o que falhou | Domínio 3: SQS × SNS |
| SNS | manda o e-mail do alarme | Domínio 3: SQS × SNS |
| S3 | guarda o bronze; bloqueado para a internet, criptografado, vai para a classe IA depois de 30 dias | Domínio 3: armazenamento (S3 × EBS × EFS), classes de armazenamento |
| CloudWatch (alarmes + logs com 14 dias) | avisa quando o coletor erra ou a DLQ enche | Domínio 2/3: monitoramento (CloudWatch × CloudTrail) |
| IAM (políticas do SAM) | o agendador só manda para a fila; o coletor só grava no bucket | Domínio 2: menor privilégio |
| CloudFormation (via SAM) | a infraestrutura inteira sobe e apaga com um comando | Domínio 3: infraestrutura como código |

## Passo a passo do deploy (quem faz é o Gabriel: conta, senha e cartão são dele)

**1. Primeiro, antes de qualquer serviço: alarme de gasto.** Console → Billing → Budgets → *Create budget* → *Zero spend budget* (ou US$ 1) com o seu e-mail. Também ligar MFA na conta root e criar um usuário IAM para o dia a dia.

2. Instalar a AWS CLI e a AWS SAM CLI (instaladores oficiais da AWS) e rodar `aws configure` com a chave do **usuário IAM**, nunca da root.

3. Na pasta `aws/`:

```powershell
sam validate --lint
sam build
sam deploy --guided   # nome da pilha: jobquery; região: us-east-1 ou sa-east-1; informe EmailAlerta
```

4. Confirmar o e-mail que a AWS manda (assinatura do SNS).
5. Testar sem esperar o horário: console da Lambda → `AgendadorFunction` → *Test*. Conferir o bucket e os logs.
6. **Para apagar tudo:** esvaziar o bucket e rodar `sam delete`.

## Custo estimado (é estimativa, não medição)

Uso previsto com 1 estado e 10 termos: ~300 execuções do coletor por mês, ~30 s cada, 256 MB → ~2.300 GB-segundo/mês; ~600 pedidos à fila; alguns MB no S3.

| Serviço | Uso previsto | Cota grátis citada pela AWS* |
|---|---|---|
| Lambda | ~330 execuções, ~2.300 GB-s | 1 milhão de execuções e 400 mil GB-s por mês |
| SQS | ~1.000 pedidos | 1 milhão de pedidos por mês |
| SNS | poucos e-mails | 1.000 e-mails por mês |
| CloudWatch | 2 alarmes, poucos MB de log | 10 alarmes e 5 GB de logs |
| S3 | poucos MB | coberto pelos créditos do plano gratuito |

\* Cotas segundo a página do AWS Free Tier (aws.amazon.com/free), lida em 20/12/2026 só pelo resumo da busca. **Conferir na página antes do deploy**: as regras do Free Tier mudaram em julho de 2025 (créditos de US$ 100 + até US$ 100, plano gratuito de 6 meses). Com 3 estados e mais termos, o uso multiplica, mas continua muito abaixo dessas cotas.

## Trade-offs

- **Python na Lambda, não Kotlin:** a Lambda em Python sobe em milissegundos e o pacote é minúsculo; a JVM tem partida a frio de segundos. O Kotlin e o Java ficaram onde rodam o tempo todo (o processador e a API).
- **SQS aqui, Kafka no notebook:** o SQS é gerenciado, cobra por pedido e cabe na cota grátis; o Kafka guarda o histórico e permite replay, mas na AWS (MSK) custa por hora ligado. Para coleta diária, o SQS ganha.
- **`MaximumConcurrency: 2`:** limita os coletores em paralelo, para não martelar o portal (o mesmo espírito da pausa de 2 s).
- **Limite de 15 min da Lambda:** por isso cada mensagem é uma busca pequena (≤ 9 páginas, < 1 min), e não um estado inteiro.

## Terraform (28/12/2026)

`terraform/` descreve o mesmo sistema do `template.yaml` (SAM), mais um alarme de "não rodou hoje" e um painel. Use **um ou outro** na conta, nunca os dois. Ainda não foi aplicado na AWS.

```
py aws/empacotar.py          # gera o zip das Lambdas
cd aws/terraform
terraform init
terraform test               # não precisa de conta AWS
```
