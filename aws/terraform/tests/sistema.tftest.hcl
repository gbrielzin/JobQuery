# A AWS de mentira devolve textos aleatórios; aqui damos ARNs com cara de verdade, porque o plugin confere o formato.
mock_provider "aws" {
  mock_resource "aws_s3_bucket" {
    defaults = { arn = "arn:aws:s3:::jobquery-bronze-teste" }
  }
  mock_resource "aws_sqs_queue" {
    defaults = { arn = "arn:aws:sqs:sa-east-1:123456789012:fila", url = "https://sqs.sa-east-1.amazonaws.com/123456789012/fila" }
  }
  mock_resource "aws_dynamodb_table" {
    defaults = { arn = "arn:aws:dynamodb:sa-east-1:123456789012:table/teste" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::123456789012:role/teste" }
  }
  mock_resource "aws_lambda_function" {
    defaults = { arn = "arn:aws:lambda:sa-east-1:123456789012:function:teste" }
  }
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:sa-east-1:123456789012:alerta" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    defaults = { arn = "arn:aws:logs:sa-east-1:123456789012:log-group:teste" }
  }
}

variables {
  email_alerta = "teste@example.com"
}

run "fila_nao_perde_busca" {
  command = apply
  assert {
    condition     = jsondecode(aws_sqs_queue.buscas.redrive_policy).maxReceiveCount == 3
    error_message = "Depois de 3 falhas a busca precisa ir para a DLQ."
  }
  assert {
    condition     = aws_sqs_queue.buscas.visibility_timeout_seconds >= 6 * aws_lambda_function.coletor.timeout
    error_message = "A fila precisa esperar 6x o tempo do coletor, senão a mesma busca roda duas vezes."
  }
  assert {
    condition     = one(aws_lambda_event_source_mapping.fila_para_coletor.scaling_config).maximum_concurrency == 2
    error_message = "No máximo 2 coletores ao mesmo tempo."
  }
}

run "permissao_minima" {
  command = apply
  assert {
    condition     = !strcontains(join("", [aws_iam_role_policy.agendador.policy, aws_iam_role_policy.coletor.policy, aws_iam_role_policy.despertador.policy]), "\"*\"")
    error_message = "Nenhuma permissão pode valer para tudo."
  }
  assert {
    condition     = toset([for a in flatten(jsondecode(aws_iam_role_policy.coletor.policy).Statement[*].Action) : a if startswith(a, "s3:")]) == toset(["s3:PutObject"])
    error_message = "No S3, o coletor só pode gravar: nem ler, nem apagar."
  }
  assert {
    condition     = toset([for a in flatten(jsondecode(aws_iam_role_policy.coletor.policy).Statement[*].Action) : a if startswith(a, "dynamodb:")]) == toset(["dynamodb:UpdateItem"])
    error_message = "No DynamoDB, o coletor só pode marcar a vaga como vista."
  }
  assert {
    condition     = toset([for a in flatten(jsondecode(aws_iam_role_policy.agendador.policy).Statement[*].Action) : a if !startswith(a, "logs:")]) == toset(["sqs:SendMessage"])
    error_message = "O agendador só pode mandar mensagem para a fila."
  }
}

run "memoria_nao_cresce_para_sempre" {
  command = apply
  assert {
    condition     = one(aws_dynamodb_table.vistas.ttl).enabled && one(aws_dynamodb_table.vistas.ttl).attribute_name == "expira"
    error_message = "Sem TTL a tabela guarda vaga antiga para sempre."
  }
  assert {
    condition     = aws_dynamodb_table.vistas.billing_mode == "PAY_PER_REQUEST"
    error_message = "Capacidade fixa cobra mesmo parada."
  }
}

run "observabilidade" {
  command = apply
  assert {
    condition     = alltrue([for a in aws_cloudwatch_metric_alarm.alarme : contains(a.alarm_actions, aws_sns_topic.alerta.arn)])
    error_message = "Todo alarme precisa avisar alguém."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.alarme["nao-rodou-hoje"].treat_missing_data == "breaching"
    error_message = "Se nada rodar, a falta de dado precisa disparar o alarme."
  }
  assert {
    condition     = length(jsondecode(aws_cloudwatch_dashboard.painel.dashboard_body).widgets) == 4
    error_message = "O painel precisa responder às 4 perguntas."
  }
  assert {
    condition     = aws_cloudwatch_log_group.agendador.retention_in_days == 14 && aws_cloudwatch_log_group.coletor.retention_in_days == 14
    error_message = "Log sem prazo custa para sempre."
  }
}
