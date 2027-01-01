# Networking module

The current serverless baseline does not need VPC resources. This intentionally inert module asserts that `enabled` remains false and creates no resources. If a future deployment needs private connectivity, replace it with an explicitly designed VPC/endpoints module and pass no public management ports. Input/output: `enabled` (must be false).
