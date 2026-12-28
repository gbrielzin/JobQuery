# Roda com "terraform test". O mock_provider finge ser a AWS: sem conta, sem custo.
mock_provider "aws" {}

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
