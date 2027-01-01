variable "name" {
  type        = string
  description = "Prefix for Bedrock and S3 Vectors resource names."
}
variable "region" {
  type        = string
  description = "AWS Region for Bedrock and S3 Vectors."
}
variable "runtime_role_name" {
  type        = string
  description = "Application role that invokes the model and retrieves knowledge."
}
variable "runbook_bucket_arn" {
  type        = string
  description = "Private S3 bucket ARN containing the runbooks."
}
variable "model_id" {
  type        = string
  description = "Bedrock Runtime model or inference profile ID."
}
variable "foundation_model_id" {
  type        = string
  description = "Underlying Bedrock foundation model ID used by the inference profile."
}
variable "tags" {
  type        = map(string)
  description = "Tags for Bedrock and vector resources."
  default     = {}
}
