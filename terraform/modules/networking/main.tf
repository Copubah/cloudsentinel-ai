check "networking_not_enabled_without_design" {
  assert {
    condition     = var.enabled == false
    error_message = "Networking resources are intentionally not implemented; the serverless baseline has no VPC or management ports."
  }
}
