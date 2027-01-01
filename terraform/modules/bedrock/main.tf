data "aws_partition" "current" {}
data "aws_caller_identity" "current" {}

locals {
  embedding_model_arn   = "arn:${data.aws_partition.current.partition}:bedrock:${var.region}::foundation-model/amazon.titan-embed-text-v2:0"
  inference_profile_arn = "arn:${data.aws_partition.current.partition}:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:inference-profile/${var.model_id}"
  foundation_model_arn  = "arn:${data.aws_partition.current.partition}:bedrock:*::foundation-model/${var.foundation_model_id}"
  knowledge_base_arn    = "arn:${data.aws_partition.current.partition}:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:knowledge-base/${aws_bedrockagent_knowledge_base.runbooks.id}"
}

resource "aws_s3vectors_vector_bucket" "runbooks" {
  vector_bucket_name = "${var.name}-vectors"
  tags               = var.tags
}

resource "aws_s3vectors_index" "runbooks" {
  index_name         = "runbooks-index"
  vector_bucket_name = aws_s3vectors_vector_bucket.runbooks.vector_bucket_name
  data_type          = "float32"
  dimension          = 1024
  distance_metric    = "cosine"
  tags               = var.tags
}

data "aws_iam_policy_document" "knowledge_base_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["bedrock.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
    condition {
      test     = "ArnLike"
      variable = "aws:SourceArn"
      values   = ["arn:${data.aws_partition.current.partition}:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:knowledge-base/*"]
    }
  }
}

resource "aws_iam_role" "knowledge_base" {
  name               = "${var.name}-bedrock-kb"
  assume_role_policy = data.aws_iam_policy_document.knowledge_base_assume.json
  tags               = var.tags
}

resource "aws_iam_role_policy" "knowledge_base" {
  name = "${var.name}-bedrock-kb"
  role = aws_iam_role.knowledge_base.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = local.embedding_model_arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = var.runbook_bucket_arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "${var.runbook_bucket_arn}/runbooks/*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3vectors:GetIndex", "s3vectors:QueryVectors", "s3vectors:PutVectors", "s3vectors:DeleteVectors", "s3vectors:GetVectors"]
        Resource = aws_s3vectors_index.runbooks.index_arn
      }
    ]
  })
}

resource "aws_bedrockagent_knowledge_base" "runbooks" {
  name     = "${var.name}-runbooks"
  role_arn = aws_iam_role.knowledge_base.arn
  knowledge_base_configuration {
    type = "VECTOR"
    vector_knowledge_base_configuration {
      embedding_model_arn = local.embedding_model_arn
    }
  }
  storage_configuration {
    type = "S3_VECTORS"
    s3_vectors_configuration {
      vector_bucket_arn = aws_s3vectors_vector_bucket.runbooks.vector_bucket_arn
      index_name        = aws_s3vectors_index.runbooks.index_name
    }
  }
  tags       = var.tags
  depends_on = [aws_iam_role_policy.knowledge_base]
}

resource "aws_bedrockagent_data_source" "runbooks" {
  knowledge_base_id = aws_bedrockagent_knowledge_base.runbooks.id
  name              = "${var.name}-runbooks-s3"
  data_source_configuration {
    type = "S3"
    s3_configuration {
      bucket_arn         = var.runbook_bucket_arn
      inclusion_prefixes = ["runbooks/"]
    }
  }
}

resource "aws_iam_role_policy" "runtime" {
  name = "${var.runtime_role_name}-bedrock"
  role = var.runtime_role_name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = [local.inference_profile_arn, local.foundation_model_arn]
      },
      {
        Effect   = "Allow"
        Action   = ["bedrock:Retrieve"]
        Resource = local.knowledge_base_arn
      }
    ]
  })
  depends_on = [aws_bedrockagent_knowledge_base.runbooks]
}
