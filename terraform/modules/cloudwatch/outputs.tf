output "log_group_name" {
  value       = aws_cloudwatch_log_group.lambda.name
  description = "Lambda log group name."
}
output "log_group_arn" {
  value       = aws_cloudwatch_log_group.lambda.arn
  description = "Lambda log group ARN."
}
output "error_alarm_arn" {
  value       = aws_cloudwatch_metric_alarm.lambda_errors.arn
  description = "Lambda errors alarm ARN."
}
