# Passo 1 do Terraform: só o S3 (o mesmo bucket "bronze" que está em ../template.yaml).

terraform {
  required_version = ">= 1.7" # 1.7 trouxe o mock_provider, usado no teste
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.regiao
}

variable "regiao" {
  description = "Região da AWS onde o bucket é criado."
  type        = string
  default     = "sa-east-1" # São Paulo
}

# 1. O bucket: guarda o JSON cru das vagas.
resource "aws_s3_bucket" "bronze" {
  bucket_prefix = "jobquery-bronze-" # o nome é único no mundo; a AWS completa o final
}

# 2. Fechado para a internet.
resource "aws_s3_bucket_public_access_block" "bronze" {
  bucket                  = aws_s3_bucket.bronze.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# 3. Criptografado em repouso.
resource "aws_s3_bucket_server_side_encryption_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# 4. Depois de 30 dias, vai para uma classe mais barata (acesso infrequente).
resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  rule {
    id     = "bronze-vai-para-ia-depois-de-30-dias"
    status = "Enabled"
    filter {} # vazio = vale para todos os arquivos
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
  }
}

output "bucket" {
  description = "Nome do bucket criado."
  value       = aws_s3_bucket.bronze.id
}
