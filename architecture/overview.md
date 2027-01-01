# Architecture overview

## Phase 1 decisions

- Use a serverless request and analysis path to avoid an always-on service for the initial deployment.
- Keep Terraform environment roots thin and compose reusable modules.
- Keep event parsing, AWS adapters, Bedrock calls, incident persistence, and remediation policy in separate Python packages.
- Store runbooks in S3 and retrieve grounded source material before asking Bedrock for recommendations.
- Store validated incident records in DynamoDB, retaining evidence and runbook citations.
- Keep remediation behind an independent approval gate, disabled by default, with an explicit allowlist and audit trail.
- Keep model, Region, table, and bucket configuration outside source code.
- Provision a multi-Region CloudTrail management event trail with validated S3 delivery and a CloudWatch destination.

## Data flow

1. API Gateway receives an authorized request; EventBridge can also send CloudWatch alarms in `ALARM` state directly to Lambda.
2. Lambda gathers CloudWatch evidence or accepts a supported simulated event.
3. The analyzer groups events and builds a bounded incident context.
4. Runbook retrieval returns relevant passages and source references.
5. Bedrock produces a structured analysis that is checked before use.
6. The application persists the report and lifecycle state in DynamoDB.
7. A human may approve a specific allowlisted remediation operation; execution and outcome are audited.

## Trust boundaries

API callers, log content, retrieved documents, and model output are untrusted inputs. The application validates requests and model responses, minimizes sensitive context sent to Bedrock, and never treats generated text as executable instructions. Runtime roles receive only the permissions needed for their functions. Network access to management ports is not part of the design.
