variable "bucket_name" {
  type        = string
  description = "Globally unique runbook bucket name."
}
variable "tags" {
  type        = map(string)
  description = "Tags for bucket resources."
  default     = {}
}
