output "invoke_url" {
  value       = aws_api_gateway_stage.stage.invoke_url
  description = "IAM authenticated API invoke URL."
}
output "api_id" {
  value       = aws_api_gateway_rest_api.api.id
  description = "API Gateway REST API ID."
}
