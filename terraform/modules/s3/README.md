# S3 module

Creates a private runbook bucket with S3 public access blocks, bucket-owner enforced ownership, versioning, AES-256 server-side encryption, and expiration for noncurrent object versions. It intentionally does not force-delete objects. The Lambda can list the bucket and read `runbooks/*`; the Bedrock Knowledge Base role can read the same prefix. Inputs: bucket name and tags. Outputs: bucket name/ARN.
