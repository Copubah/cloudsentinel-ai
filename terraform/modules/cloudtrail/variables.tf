variable "name" {
  type        = string
  description = "CloudTrail resource name prefix."
}
variable "region" {
  type        = string
  description = "AWS Region where the trail and CloudWatch log group are managed."
}
variable "account_id" {
  type        = string
  description = "AWS account ID used to scope CloudTrail S3 writes."
}
variable "tags" {
  type        = map(string)
  description = "Tags for CloudTrail resources."
  default     = {}
}
