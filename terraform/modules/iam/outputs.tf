output "role_arn" {
  value       = aws_iam_role.lambda.arn
  description = "Lambda execution role ARN."
}
output "role_name" {
  value       = aws_iam_role.lambda.name
  description = "Lambda execution role name."
}
