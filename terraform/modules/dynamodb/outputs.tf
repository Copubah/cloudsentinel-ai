output "table_name" {
  value       = aws_dynamodb_table.incidents.name
  description = "Incident table name."
}
output "table_arn" {
  value       = aws_dynamodb_table.incidents.arn
  description = "Incident table ARN."
}
