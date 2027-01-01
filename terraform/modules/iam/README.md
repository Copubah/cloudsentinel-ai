# IAM module

Creates the Lambda execution role. Its inline policy scopes DynamoDB actions to the incident table, runbook reads to the `runbooks/` prefix, CloudWatch filtering to the configured source group ARNs, and EC2 reboot to exact instance ARNs. Empty source/target lists omit those statements. Bedrock invoke/retrieve permissions are attached by the Bedrock module. Inputs: role name, table/bucket/log ARNs, source log ARNs, instance ARNs, and tags. Outputs: role ARN/name.
