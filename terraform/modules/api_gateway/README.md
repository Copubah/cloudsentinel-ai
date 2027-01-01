# API Gateway module

Creates a regional API Gateway REST API with an AWS_IAM authorized catch-all for the application routes, Lambda proxy integration, request throttling, access logs, and error-level execution logs. Also configures the account-level API Gateway CloudWatch role; deploy environments in separate accounts/Regions to avoid shared account setting conflicts. Inputs: API name, Lambda ARNs, stage, throttles, tags. Output: stage invoke URL and API ID. API Gateway CloudWatch role writes logs to CloudWatch; application request data tracing is disabled.
