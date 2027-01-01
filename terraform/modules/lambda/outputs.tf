output "function_arn" {
  value       = aws_lambda_function.app.arn
  description = "Lambda function ARN."
}
output "function_name" {
  value       = aws_lambda_function.app.function_name
  description = "Lambda function name."
}
output "invoke_arn" {
  value       = aws_lambda_function.app.invoke_arn
  description = "Lambda invocation ARN for API Gateway integration."
}
output "alarm_event_rule_arn" {
  value       = aws_cloudwatch_event_rule.alarm_state.arn
  description = "EventBridge rule that forwards CloudWatch alarm state changes."
}
