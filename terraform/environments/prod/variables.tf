variable "project_name" {
  type        = string
  description = "Short project identifier used in resource names and tags."
  default     = "cloudsentinel"
  validation {
    condition     = can(regex("^[a-z0-9-]{1,20}$", var.project_name))
    error_message = "project_name must use 1-20 lowercase letters, digits, or hyphens."
  }
}
variable "environment" {
  type        = string
  description = "Deployment environment name."
  default     = "prod"
  validation {
    condition     = var.environment == "prod"
    error_message = "The production root requires environment = prod."
  }
}
variable "aws_region" {
  type        = string
  description = "AWS Region for the application stack and Bedrock Runtime endpoint."
  default     = "us-east-1"
}
variable "bedrock_model_id" {
  type        = string
  description = "Bedrock model or inference profile ID enabled for this account and Region."
  default     = "us.anthropic.claude-haiku-5-5"
}
variable "bedrock_foundation_model_id" {
  type        = string
  description = "Underlying model ID routed by bedrock_model_id."
  default     = "anthropic.claude-haiku-5-5"
}
variable "remediation_enabled" {
  type        = bool
  description = "Whether approved allowlisted remediation requests may execute."
  default     = false
}
variable "allowed_remediation_instance_ids" {
  type        = list(string)
  description = "Explicit EC2 instance IDs permitted for the reboot_instance operation."
  default     = []
  validation {
    condition     = alltrue([for id in var.allowed_remediation_instance_ids : can(regex("^i-[0-9a-f]+$", id))])
    error_message = "Each remediation target must be an EC2 instance ID."
  }
}
variable "source_log_group_names" {
  type        = list(string)
  description = "Exact CloudWatch log groups the analyzer may read. Empty disables live log retrieval."
  default     = []
  validation {
    condition     = alltrue([for name in var.source_log_group_names : can(regex("^[A-Za-z0-9_./#-]{1,512}$", name))])
    error_message = "Source log group names must be exact names without wildcard characters."
  }
}
variable "api_throttle_rate_limit" {
  type        = number
  description = "Steady-state API request rate per second."
  default     = 25
}
variable "api_throttle_burst_limit" {
  type        = number
  description = "Maximum short API request burst."
  default     = 50
}
