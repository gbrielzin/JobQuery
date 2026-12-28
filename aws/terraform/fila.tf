# Passo 2: a fila. O agendador pede, o coletor faz, e um não trava o outro.

# Guarda por 14 dias a busca que falhou 3 vezes, para alguém olhar.
resource "aws_sqs_queue" "buscas_dlq" {
  name                      = "jobquery-buscas-dlq"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "buscas" {
  name                       = "jobquery-buscas"
  visibility_timeout_seconds = 6 * aws_lambda_function.coletor.timeout # 6x o tempo do coletor: recomendação da AWS
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.buscas_dlq.arn
    maxReceiveCount     = 3
  })
}
