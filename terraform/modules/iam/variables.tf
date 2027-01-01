variable "name" {
  type        = string
  description = "IAM role name."
}
variable "table_arn" {
  type        = string
  description = "Incident table ARN."
}
variable "bucket_arn" {
  type        = string
  description = "Runbook bucket ARN."
}
variable "log_group_arn" {
  type        = string
  description = "Application CloudWatch log group ARN."
}
variable "source_log_group_arns" {
  type        = list(string)
  description = "CloudWatch log group ARNs that this function may inspect."
  default     = []
}
variable "allowed_instance_arns" {
  type        = list(string)
  description = "Exact EC2 instance ARNs permitted for reboot."
  default     = []
}
variable "tags" {
  type        = map(string)
  description = "Tags for IAM resources."
  default     = {}
}
