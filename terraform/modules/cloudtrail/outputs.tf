output "trail_arn" {
  value       = aws_cloudtrail.audit.arn
  description = "Multi-Region CloudTrail trail ARN."
}
output "log_bucket_name" {
  value       = aws_s3_bucket.audit.bucket
  description = "Private bucket that stores validated CloudTrail logs."
}
output "log_group_name" {
  value       = aws_cloudwatch_log_group.audit.name
  description = "CloudWatch log group for CloudTrail events."
}
