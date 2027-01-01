output "knowledge_base_id" {
  value       = aws_bedrockagent_knowledge_base.runbooks.id
  description = "Bedrock Knowledge Base ID."
}
output "data_source_id" {
  value       = aws_bedrockagent_data_source.runbooks.data_source_id
  description = "S3 data source ID; run an ingestion job after syncing runbooks."
}
output "vector_bucket_arn" {
  value       = aws_s3vectors_vector_bucket.runbooks.vector_bucket_arn
  description = "S3 Vectors bucket ARN used for Knowledge Base embeddings."
}
output "model_arn" {
  value       = local.inference_profile_arn
  description = "Bedrock Runtime inference profile ARN."
}
