# Passo 5: memória de quais vagas já foram vistas. Busca sempre pela chave, sem JOIN: caso de NoSQL.

resource "aws_dynamodb_table" "vistas" {
  name         = "jobquery-vagas-vistas"
  billing_mode = "PAY_PER_REQUEST" # paga por uso: o coletor roda 1x por dia
  hash_key     = "id"
  attribute {
    name = "id"
    type = "S"
  }
  ttl {
    attribute_name = "expira"
    enabled        = true
  }
}
