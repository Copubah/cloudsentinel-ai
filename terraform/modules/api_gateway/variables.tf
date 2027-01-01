variable "name" {
  type        = string
  description = "API name."
}
variable "lambda_arn" {
  type        = string
  description = "Backend Lambda function ARN."
}
variable "lambda_invoke_arn" {
  type        = string
  description = "Backend Lambda invoke ARN."
}
variable "stage_name" {
  type        = string
  description = "API deployment stage name."
}
variable "rate_limit" {
  type        = number
  description = "Steady API request rate per second."
  default     = 10
}
variable "burst_limit" {
  type        = number
  description = "Maximum API request burst."
  default     = 20
}
variable "tags" {
  type        = map(string)
  description = "Tags for API resources."
  default     = {}
}
