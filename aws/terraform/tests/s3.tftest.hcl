# Roda com "terraform test". O mock_provider finge ser a AWS: sem conta, sem custo.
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

run "bucket_seguro_e_barato" {
  command = apply

  assert {
    condition = alltrue([
      aws_s3_bucket_public_access_block.bronze.block_public_acls,
      aws_s3_bucket_public_access_block.bronze.block_public_policy,
      aws_s3_bucket_public_access_block.bronze.ignore_public_acls,
      aws_s3_bucket_public_access_block.bronze.restrict_public_buckets,
    ])
    error_message = "O bucket precisa ficar fechado para a internet."
  }

  assert {
    condition     = one(one(aws_s3_bucket_server_side_encryption_configuration.bronze.rule).apply_server_side_encryption_by_default).sse_algorithm == "AES256"
    error_message = "O bucket precisa ser criptografado."
  }

  assert {
    condition     = one(aws_s3_bucket_lifecycle_configuration.bronze.rule[0].transition).days == 30
    error_message = "Os arquivos precisam ir para a classe barata depois de 30 dias."
  }
}
