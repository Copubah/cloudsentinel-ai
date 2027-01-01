variable "log_group_name" {
  type        = string
  description = "Lambda log group name."
}
variable "function_name" {
  type        = string
  description = "Lambda function name monitored by the errors alarm."
}
variable "environment" {
  type        = string
  description = "Environment name used to select retention."
}
variable "tags" {
  type        = map(string)
  description = "Tags for observability resources."
  default     = {}
}
