# Passo 4: observabilidade. Saber que quebrou, e também saber que parou de rodar.

variable "email_alerta" {
  description = "E-mail que recebe os alarmes. A AWS manda um link de confirmação."
  type        = string
  sensitive   = true
}

resource "aws_sns_topic" "alerta" {
  name = "jobquery-alerta"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerta.arn
  protocol  = "email"
  endpoint  = var.email_alerta
}

locals {
  alarmes = {
    coletor-com-erro = {
      descricao = "O coletor deu erro: portal fora do ar ou formato mudou."
      namespace = "AWS/Lambda", metrica = "Errors", estatistica = "Sum"
      dimensoes = { FunctionName = aws_lambda_function.coletor.function_name }
      periodo   = 300, comparacao = "GreaterThanOrEqualToThreshold", limite = 1
      sem_dado  = "notBreaching"
    }
    busca-desistida = {
      descricao = "Uma busca falhou 3 vezes e caiu na DLQ."
      namespace = "AWS/SQS", metrica = "ApproximateNumberOfMessagesVisible", estatistica = "Maximum"
      dimensoes = { QueueName = aws_sqs_queue.buscas_dlq.name }
      periodo   = 300, comparacao = "GreaterThanOrEqualToThreshold", limite = 1
      sem_dado  = "notBreaching"
    }
    # O erro silencioso: nada falhou porque nada rodou. Aqui a FALTA de dado dispara o alarme.
    nao-rodou-hoje = {
      descricao = "O agendador não rodou nas últimas 24 horas."
      namespace = "AWS/Lambda", metrica = "Invocations", estatistica = "Sum"
      dimensoes = { FunctionName = aws_lambda_function.agendador.function_name }
      periodo   = 86400, comparacao = "LessThanThreshold", limite = 1
      sem_dado  = "breaching"
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "alarme" {
  for_each            = local.alarmes
  alarm_name          = "jobquery-${each.key}"
  alarm_description   = each.value.descricao
  namespace           = each.value.namespace
  metric_name         = each.value.metrica
  statistic           = each.value.estatistica
  dimensions          = each.value.dimensoes
  period              = each.value.periodo
  evaluation_periods  = 1
  comparison_operator = each.value.comparacao
  threshold           = each.value.limite
  treat_missing_data  = each.value.sem_dado
  alarm_actions       = [aws_sns_topic.alerta.arn]
}

resource "aws_cloudwatch_dashboard" "painel" {
  dashboard_name = "jobquery"
  dashboard_body = jsonencode({
    widgets = [for i, w in [
      { titulo = "Está rodando? (execuções)", stat = "Sum", metricas = [
        ["AWS/Lambda", "Invocations", "FunctionName", aws_lambda_function.agendador.function_name],
        ["AWS/Lambda", "Invocations", "FunctionName", aws_lambda_function.coletor.function_name],
      ] },
      { titulo = "Está falhando? (erros)", stat = "Sum", metricas = [
        ["AWS/Lambda", "Errors", "FunctionName", aws_lambda_function.agendador.function_name],
        ["AWS/Lambda", "Errors", "FunctionName", aws_lambda_function.coletor.function_name],
      ] },
      { titulo = "Está lento? (duração p90, ms)", stat = "p90", metricas = [
        ["AWS/Lambda", "Duration", "FunctionName", aws_lambda_function.coletor.function_name],
      ] },
      { titulo = "Está acumulando? (fila e DLQ)", stat = "Maximum", metricas = [
        ["AWS/SQS", "ApproximateNumberOfMessagesVisible", "QueueName", aws_sqs_queue.buscas.name],
        ["AWS/SQS", "ApproximateNumberOfMessagesVisible", "QueueName", aws_sqs_queue.buscas_dlq.name],
      ] },
      ] : {
      type       = "metric", width = 12, height = 6, x = (i % 2) * 12, y = floor(i / 2) * 6
      properties = { title = w.titulo, metrics = w.metricas, stat = w.stat, period = 300, region = var.regiao, view = "timeSeries" }
    }]
  })
}
