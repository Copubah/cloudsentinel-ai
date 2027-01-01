variable "function_name" {
  type        = string
  description = "Lambda function name."
}
variable "role_arn" {
  type        = string
  description = "Execution role ARN."
}
variable "package_path" {
  type        = string
  description = "Path to the built deployment ZIP package."
}
variable "environment" {
  type        = map(string)
  description = "Non-secret Lambda environment configuration."
}
variable "memory_size" {
  type        = number
  description = "Lambda memory in MiB."
  default     = 512
}
variable "timeout" {
  type        = number
  description = "Maximum invocation duration in seconds."
  default     = 60
}
variable "tags" {
  type        = map(string)
  description = "Tags for Lambda resources."
  default     = {}
}
