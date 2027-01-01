output "api_invoke_url" {
  value       = module.api_gateway.invoke_url
  description = "API Gateway base URL. Requests must be signed with AWS IAM credentials."
}
output "incident_table_name" {
  value       = module.dynamodb.table_name
  description = "DynamoDB incident table."
}
output "runbook_bucket_name" {
  value       = module.s3.bucket_name
  description = "Private S3 runbook bucket."
}
output "lambda_function_name" {
  value       = module.lambda.function_name
  description = "Application Lambda function name."
}
output "knowledge_base_id" {
  value       = module.bedrock.knowledge_base_id
  description = "Bedrock Knowledge Base ID."
}
output "knowledge_base_data_source_id" {
  value       = module.bedrock.data_source_id
  description = "Data source ID to use for ingestion after runbook sync."
}
output "cloudtrail_arn" {
  value       = module.cloudtrail.trail_arn
  description = "Multi-Region CloudTrail trail ARN."
}
