# ADR-008 — Infraestrutura em Terraform e alarme para quando nada roda

**Status:** Aceito, ainda não aplicado na AWS (28/12/2026) · **Código:** `aws/terraform/`

## Contexto: o que aconteceu
A infraestrutura já existia em SAM (`aws/template.yaml`), só da AWS e sem teste. Os alarmes tocavam quando algo **falhava**. Se o agendador nem ligasse, nada falharia e a coleta pararia em silêncio.

## Decisão
- Reescrever em **Terraform**, a ferramenta citada nas vagas-alvo e usada em várias nuvens. O motivo é também de carreira, e fica dito.
- Alarme **"não rodou hoje"**: a falta de dado conta como problema (`treat_missing_data = "breaching"`).
- Painel com 4 perguntas: está rodando? falhando? lento? acumulando?
- Permissão mínima: o coletor só grava no S3, não lê nem apaga.

## Resultado
4 testes rodam sem conta AWS. Cinco erros foram plantados de propósito (limite de tentativas, permissão no S3, permissão para tudo, alarme de silêncio e log sem prazo) e os testes reprovaram os cinco.

## O que se perdeu
- Dois arquivos descrevem o mesmo sistema até o primeiro deploy: usar **um ou outro**.
- O teste usa uma AWS de mentira: prova a descrição, não que a AWS aceita.
