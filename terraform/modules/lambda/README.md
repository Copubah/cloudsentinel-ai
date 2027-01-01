# Lambda module

Creates the Python 3.12 ARM64 Lambda from a prebuilt ZIP, with bounded timeout/memory, environment configuration, active tracing, and tags. Run `scripts/package_lambda.sh` before planning. An EventBridge rule forwards CloudWatch alarms entering `ALARM` state into the Lambda for incident creation. It does not create the IAM role or log group; the environment root composes those modules. Inputs: function name, role ARN, package path, environment, size, timeout, and tags. Outputs: function ARN/name/invoke ARN and alarm rule ARN.
