data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}

locals {
  prefix       = "${var.project_name}-${var.environment}"
  runbook_name = "${var.project_name}-${var.environment}-${data.aws_caller_identity.current.account_id}-runbooks"
  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
  allowed_instance_arns = [for id in var.allowed_remediation_instance_ids : "arn:${data.aws_partition.current.partition}:ec2:${var.aws_region}:${data.aws_caller_identity.current.account_id}:instance/${id}"]
  package_path          = "${path.root}/../../../build/cloudsentinel.zip"
}

module "s3" {
  source      = "../../modules/s3"
  bucket_name = local.runbook_name
  tags        = local.tags
}

module "dynamodb" {
  source      = "../../modules/dynamodb"
  table_name  = "${local.prefix}-incidents"
  environment = var.environment
  tags        = local.tags
}

module "cloudwatch" {
  source         = "../../modules/cloudwatch"
  log_group_name = "/aws/lambda/${local.prefix}-api"
  function_name  = "${local.prefix}-api"
  environment    = var.environment
  tags           = local.tags
}

module "cloudtrail" {
  source     = "../../modules/cloudtrail"
  name       = "${local.prefix}-audit"
  region     = var.aws_region
  account_id = data.aws_caller_identity.current.account_id
  tags       = local.tags
}

locals {
  source_log_group_names = concat(var.source_log_group_names, [module.cloudtrail.log_group_name])
  source_log_group_arns  = [for name in local.source_log_group_names : "arn:${data.aws_partition.current.partition}:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:${name}:*"]
}

module "iam" {
  source                = "../../modules/iam"
  name                  = "${local.prefix}-lambda"
  table_arn             = module.dynamodb.table_arn
  bucket_arn            = module.s3.bucket_arn
  log_group_arn         = module.cloudwatch.log_group_arn
  allowed_instance_arns = local.allowed_instance_arns
  source_log_group_arns = local.source_log_group_arns
  tags                  = local.tags
}

module "bedrock" {
  source              = "../../modules/bedrock"
  name                = local.prefix
  runtime_role_name   = "${local.prefix}-lambda"
  region              = var.aws_region
  runbook_bucket_arn  = module.s3.bucket_arn
  model_id            = var.bedrock_model_id
  foundation_model_id = var.bedrock_foundation_model_id
  tags                = local.tags
  depends_on          = [module.iam]
}

module "lambda" {
  source        = "../../modules/lambda"
  function_name = "${local.prefix}-api"
  role_arn      = module.iam.role_arn
  package_path  = local.package_path
  environment = {
    AWS_REGION                       = var.aws_region
    INCIDENT_TABLE_NAME              = module.dynamodb.table_name
    RUNBOOK_BUCKET_NAME              = module.s3.bucket_name
    BEDROCK_MODEL_ID                 = var.bedrock_model_id
    BEDROCK_KNOWLEDGE_BASE_ID        = module.bedrock.knowledge_base_id
    REMEDIATION_ENABLED              = tostring(var.remediation_enabled)
    ALLOWED_REMEDIATION_INSTANCE_IDS = join(",", var.allowed_remediation_instance_ids)
    ALLOWED_LOG_GROUP_NAMES          = join(",", local.source_log_group_names)
    LOG_GROUP_NAME                   = module.cloudwatch.log_group_name
    POWERTOOLS_SERVICE_NAME          = "cloudsentinel"
  }
  tags       = local.tags
  depends_on = [module.bedrock, module.cloudwatch]
}

module "api_gateway" {
  source            = "../../modules/api_gateway"
  name              = "${local.prefix}-api"
  lambda_arn        = module.lambda.function_arn
  lambda_invoke_arn = module.lambda.invoke_arn
  stage_name        = var.environment
  rate_limit        = var.api_throttle_rate_limit
  burst_limit       = var.api_throttle_burst_limit
  tags              = local.tags
}
