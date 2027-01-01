# CloudTrail module

Creates a multi-Region management-event trail, validates log files, and writes encrypted logs to a private versioned S3 bucket. It also sends events to a retained CloudWatch log group so an explicitly allowlisted log group can be analyzed. Data events are not enabled by default because they can add substantial volume and cost. Inputs: name, Region, account, and tags. Outputs: trail ARN, log bucket, and CloudWatch log group name.
