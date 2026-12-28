# Passo 3: as duas funções, cada uma com a permissão mínima.

variable "estados" {
  description = "Estados separados por vírgula, como o portal escreve."
  type        = string
  default     = "Espírito Santo"
}

variable "termos" {
  description = "Termos de busca separados por vírgula. Vazio = lista padrão do agendador."
  type        = string
  default     = ""
}

variable "max_paginas" {
  description = "Páginas por busca (12 vagas por página)."
  type        = number
  default     = 9
}

locals {
  pacote = "${path.module}/build/coletor.zip" # gerado por ../empacotar.py
  assume_lambda = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

# --- Agendador: 1x por dia, põe as buscas na fila -------------------------

resource "aws_cloudwatch_log_group" "agendador" {
  name              = "/aws/lambda/jobquery-agendador"
  retention_in_days = 14 # sem prazo, o log fica para sempre e custa
}

resource "aws_iam_role" "agendador" {
  name               = "jobquery-agendador"
  assume_role_policy = local.assume_lambda
}

resource "aws_iam_role_policy" "agendador" {
  name = "minima"
  role = aws_iam_role.agendador.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["sqs:SendMessage"], Resource = aws_sqs_queue.buscas.arn },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.agendador.arn}:*" },
    ]
  })
}

resource "aws_lambda_function" "agendador" {
  function_name    = "jobquery-agendador"
  role             = aws_iam_role.agendador.arn
  handler          = "agendador.handler"
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = 256
  timeout          = 30
  filename         = local.pacote
  source_code_hash = filebase64sha256(local.pacote)
  environment {
    variables = {
      QUEUE_URL = aws_sqs_queue.buscas.url
      ESTADOS   = var.estados
      TERMOS    = var.termos
    }
  }
  logging_config {
    log_format = "JSON"
    log_group  = aws_cloudwatch_log_group.agendador.name
  }
}

# O despertador: 06:00 UTC = 03:00 em Brasília.
resource "aws_iam_role" "despertador" {
  name = "jobquery-despertador"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "scheduler.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "despertador" {
  name = "minima"
  role = aws_iam_role.despertador.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = ["lambda:InvokeFunction"], Resource = aws_lambda_function.agendador.arn }]
  })
}

resource "aws_scheduler_schedule" "diario" {
  name                = "jobquery-diario"
  schedule_expression = "cron(0 6 * * ? *)"
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = aws_lambda_function.agendador.arn
    role_arn = aws_iam_role.despertador.arn
  }
}

# --- Coletor: tira da fila, busca no portal e grava no S3 -----------------

resource "aws_cloudwatch_log_group" "coletor" {
  name              = "/aws/lambda/jobquery-coletor"
  retention_in_days = 14
}

resource "aws_iam_role" "coletor" {
  name               = "jobquery-coletor"
  assume_role_policy = local.assume_lambda
}

resource "aws_iam_role_policy" "coletor" {
  name = "minima"
  role = aws_iam_role.coletor.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:PutObject"], Resource = "${aws_s3_bucket.bronze.arn}/bronze/*" },
      { Effect = "Allow", Action = ["dynamodb:UpdateItem"], Resource = aws_dynamodb_table.vistas.arn },
      { Effect = "Allow", Action = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = aws_sqs_queue.buscas.arn },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.coletor.arn}:*" },
    ]
  })
}

resource "aws_lambda_function" "coletor" {
  function_name    = "jobquery-coletor"
  role             = aws_iam_role.coletor.arn
  handler          = "coletor.handler"
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = 256
  timeout          = 60
  filename         = local.pacote
  source_code_hash = filebase64sha256(local.pacote)
  environment {
    variables = {
      BUCKET        = aws_s3_bucket.bronze.id
      MAX_PAGINAS   = tostring(var.max_paginas)
      TABELA_VISTAS = aws_dynamodb_table.vistas.name
    }
  }
  logging_config {
    log_format = "JSON"
    log_group  = aws_cloudwatch_log_group.coletor.name
  }
}

# No máximo 2 coletores ao mesmo tempo, para não sobrecarregar o portal.
resource "aws_lambda_event_source_mapping" "fila_para_coletor" {
  event_source_arn = aws_sqs_queue.buscas.arn
  function_name    = aws_lambda_function.coletor.arn
  batch_size       = 1
  scaling_config {
    maximum_concurrency = 2
  }
  depends_on = [aws_iam_role_policy.coletor]
}
