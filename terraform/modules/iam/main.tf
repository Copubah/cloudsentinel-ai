data "aws_iam_policy_document" "assume_lambda" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name               = var.name
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
  tags               = var.tags
}

locals {
  base_statements = [
    {
      Effect   = "Allow"
      Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"]
      Resource = var.table_arn
    },
    {
      Effect   = "Allow"
      Action   = ["dynamodb:Query"]
      Resource = "${var.table_arn}/index/record_type-created_at-index"
    },
    {
      Effect   = "Allow"
      Action   = ["s3:ListBucket"]
      Resource = var.bucket_arn
    },
    {
      Effect   = "Allow"
      Action   = ["s3:GetObject"]
      Resource = "${var.bucket_arn}/runbooks/*"
    },
    {
      Effect   = "Allow"
      Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource = "${var.log_group_arn}:*"
    }
  ]
  source_log_statement = length(var.source_log_group_arns) == 0 ? [] : [{
    Effect   = "Allow"
    Action   = ["logs:FilterLogEvents"]
    Resource = var.source_log_group_arns
  }]
  remediation_statement = length(var.allowed_instance_arns) == 0 ? [] : [{
    Effect   = "Allow"
    Action   = ["ec2:RebootInstances"]
    Resource = var.allowed_instance_arns
  }]
}

resource "aws_iam_role_policy" "runtime" {
  name = "${var.name}-runtime"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(
      local.base_statements,
      local.source_log_statement,
      local.remediation_statement
    )
  })
}
