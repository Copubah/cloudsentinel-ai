variable "table_name" {
  type        = string
  description = "DynamoDB incident table name."
}
variable "environment" {
  type        = string
  description = "Environment name used to select point-in-time recovery."
}
variable "tags" {
  type        = map(string)
  description = "Tags for table resources."
  default     = {}
}
