# ADR-010 — DynamoDB para lembrar quais vagas já foram vistas

**Status:** Aceito, ainda não aplicado na AWS (28/12/2026) · **Código:** `aws/coletor/coletor.py`, `aws/terraform/vistas.tf`

## Contexto
O coletor da AWS gravava tudo no S3, mas não sabia dizer **o que é novo hoje**. Dois coletores rodam ao mesmo tempo, e a mesma vaga aparece em buscas diferentes: contar na memória contaria duas vezes.

## Decisão
Uma tabela **DynamoDB** com a vaga como chave e a impressão digital do texto. A gravação é **condicional**: só acontece se a vaga é nova ou mudou, e quem confere é o banco. A marca some sozinha depois de 180 dias (TTL).

## Alternativas
| Opção | Por que não |
|---|---|
| PostgreSQL na AWS (RDS) | servidor ligado o dia todo para uma coleta por dia |
| Ler os arquivos do dia anterior no S3 | lento e não resolve dois coletores ao mesmo tempo |

## Resultado
Testado no DynamoDB local com 2 coletores e 50 vagas iguais: 50 novas e 50 iguais, nenhuma contada duas vezes. Permissão sobrando e TTL desligado, plantados de propósito, foram reprovados.

## O que se perdeu
- Não dá para perguntar "vagas por cidade" a essa tabela; isso continua no PostgreSQL.
- Uma vaga sem mudança por mais de 180 dias volta a contar como nova.

## Se escalar / se der erro (plano)
- A tabela cresce sem mudança de código; o custo cresce com o número de gravações.
- Se o S3 falhar, a vaga não é marcada e a nova tentativa ainda a vê como nova.
