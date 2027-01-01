output "bucket_name" {
  value       = aws_s3_bucket.runbooks.bucket
  description = "Runbook S3 bucket name."
}
output "bucket_arn" {
  value       = aws_s3_bucket.runbooks.arn
  description = "Runbook S3 bucket ARN."
}
