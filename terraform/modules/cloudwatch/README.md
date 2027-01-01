# CloudWatch module

Creates the Lambda log group with 14-day dev or 90-day prod retention and an alarm when at least one Lambda error occurs in a five-minute period. Inputs: log group/function names, environment, tags. Outputs: log group name/ARN and alarm ARN. API Gateway access logs are created by the API module.
