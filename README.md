# CloudSentinel AI

CloudSentinel AI is an AWS operations assistant that turns CloudWatch events into grounded incident reports. It groups errors, retrieves operational runbooks, asks Amazon Bedrock for a structured analysis, validates the response, and stores the incident in DynamoDB. A separate approval path supports one narrowly allowlisted action: rebooting an explicitly configured EC2 instance. Execution stays disabled by default.

## Problem and features

Incident responders spend time correlating log lines, locating runbooks, identifying likely causes, and writing notes. CloudSentinel keeps those steps in one traceable workflow and distinguishes measured evidence from model hypotheses.

- CloudWatch Logs filtering with bounded pagination and time windows.
- EventBridge delivery of CloudWatch alarms entering `ALARM` state into incident analysis.
- Five simulated incident types: EC2 CPU spike, RDS connection timeout, Lambda execution failure, API Gateway 5xx, and suspicious CloudTrail activity.
- Amazon Bedrock Runtime analysis with retry/backoff and strict response validation.
- Bedrock Knowledge Base RAG over S3 runbooks, with source references in each report.
- DynamoDB incident history, retrieval, and status changes.
- AWS IAM protected API and an audited human approval workflow for allowlisted EC2 reboot requests.
- Remediation disabled by default; the model cannot call AWS APIs or execute commands.

## Architecture

```mermaid
flowchart LR
  Operator[Cloud engineer] -->|SigV4 / AWS_IAM| API[API Gateway]
  API --> Lambda[Python Lambda]
  CW[CloudWatch Logs] -->|allowlisted group and window| Lambda
  Alarms[CloudWatch alarm state changes] --> EventBridge[EventBridge rule]
  EventBridge --> Lambda
  Lambda --> Analyzer[Event grouping and context]
  Analyzer --> KB[Bedrock Knowledge Base]
  S3[S3 runbooks] --> KB
  KB --> Vectors[S3 Vectors index]
  Analyzer --> Runtime[Bedrock Runtime]
  KB --> Runtime
  Lambda --> DDB[DynamoDB incidents]
  Operator -->|explicit approval| Gate[Remediation gate]
  Gate -->|allowlisted instance only| EC2[EC2 reboot API]
  Lambda --> CWApp[CloudWatch logs and alarm]
  API -. access logs .-> CWApp
  CT[CloudTrail] -. AWS API audit .-> EC2
```

Infrastructure is split into reusable Terraform modules under `terraform/modules/`, composed by separate dev and prod roots. The application is a single Lambda package organized into clear Python services. CloudTrail management events are delivered to a dedicated S3 trail bucket and CloudWatch log group. CloudWatch source log groups and EC2 remediation targets are explicit allowlists. Bedrock uses the configurable US geographic inference profile `us.anthropic.claude-haiku-5-5` by default, which can route across supported US Regions; verify account access and data residency requirements before use. The embedding index uses Amazon Titan Text Embeddings V2 with 1,024 dimensions. Check current regional availability before deployment.

## Repository structure

```text
terraform/environments/{dev,prod}/   Environment-specific Terraform roots
terraform/modules/                   IAM, Lambda, API, S3, DynamoDB, CloudWatch, CloudTrail, Bedrock, networking modules
src/cloudsentinel/                   API handler, analysis, Bedrock, RAG, incidents, remediation
knowledge-base/runbooks/             Version-controlled operational runbooks
tests/unit/                          AWS-mocked unit tests
tests/integration/                   Reserved for explicitly configured AWS checks
scripts/                             Lambda packaging, state bootstrap, runbook sync/ingestion
architecture/                       Architecture notes
docs/                                Operational documentation
```

## Requirements

- Python 3.11 or newer for local development.
- AWS CLI v2 and an AWS account for deployment.
- Terraform 1.10 or newer.
- Docker is optional; the package script downloads Python 3.12 Linux ARM64 wheels for Lambda.
- Bedrock access to the configured inference profile and Titan Text Embeddings V2 in the selected Region.
- Permissions for the deployment identity to create the Terraform-managed resources. Use short-lived role credentials; never use keys in source files.

The AWS provider is pinned to 6.75.0. Dev and prod each include a `.terraform.lock.hcl` with the published archive checksums. Terraform provider installation and schema validation could not run here because the environment cannot connect to `registry.terraform.io`.

## AWS and Bedrock setup

Pick a Region that supports Bedrock Knowledge Bases, S3 Vectors, the Titan Text Embeddings V2 model, and the selected inference profile. The default Claude Haiku 5.5 ID is the US cross-Region profile `us.anthropic.claude-haiku-5-5`; it is not an in-Region model ID. Review AWS model access, inference profile source/destination Regions, your account quotas, and data residency rules before applying. The Knowledge Base model and index settings are managed by Terraform.

Deploy dev and prod into separate AWS accounts or Regions to avoid shared account-level API Gateway CloudWatch role configuration conflicts. The deployment identity must be authorized to create IAM roles/policies, API Gateway, Lambda, S3, DynamoDB, CloudWatch, Bedrock Knowledge Base and data source resources, and S3 Vectors resources.

## Terraform deployment

### Build the Lambda package

```bash
./scripts/package_lambda.sh
```

The package script places the Python 3.12 ARM64-compatible dependencies and application code in `build/cloudsentinel.zip`. Build it before Terraform planning because the Lambda module reads that archive.

### Bootstrap remote state

The backend bucket is independent from the application Terraform state. Create it first, using a unique bucket name and the same Region selected for the environment:

```bash
./scripts/bootstrap_state_backend.sh my-org-cloudsentinel-tfstate us-east-1
```

The script enables versioning, server-side encryption, S3 public access blocks, and a policy denying insecure transport. Then copy `terraform/environments/dev/backend.tf.example` to `backend.tf` and replace the bucket name and Region. For prod, create a corresponding `backend.tf` with a separate key and preferably a separate account/backend. The configured S3 backend uses native `.tflock` state locking. Restrict backend access to the deployment identities and retain state backups.

### Initialize and apply

```bash
cp terraform/environments/dev/terraform.tfvars.example terraform/environments/dev/terraform.tfvars
# Edit Region, model ID, exact source_log_group_names, and any approved targets.
terraform -chdir=terraform/environments/dev init
terraform -chdir=terraform/environments/dev fmt -recursive
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev plan
terraform -chdir=terraform/environments/dev apply
```

`remediation_enabled` defaults to `false` and `allowed_remediation_instance_ids` defaults to an empty list. Live CloudWatch analysis is also disabled until exact source group names are configured. API methods require AWS Signature Version 4 and `AWS_IAM`; do not make them public or grant invoke access broadly. Review the full plan and AWS charges before applying.

### Upload and ingest runbooks

After apply, read `runbook_bucket_name`, `knowledge_base_id`, and `knowledge_base_data_source_id` from Terraform outputs:

```bash
./scripts/sync_runbooks.sh "$RUNBOOK_BUCKET" "$KNOWLEDGE_BASE_ID" "$DATA_SOURCE_ID"
```

The script syncs the Markdown runbooks and starts a Bedrock Knowledge Base ingestion job. Ingestion is asynchronous; check its status with `aws bedrock-agent get-ingestion-job` before running a grounded investigation.

## Python installation and local use

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m cloudsentinel.cli --scenario lambda_failure --dry-run
```

The simulation command needs no AWS credentials and does not call Bedrock. The deployed `/analyze` endpoint accepts one of `{"scenario":"lambda_failure"}`, a `monitoring_event` with service/message/timestamp fields, or a CloudWatch request with `log_group_name`, `start_time`, and `end_time` (epoch milliseconds). Live source groups must exactly match `source_log_group_names`. CloudWatch alarms entering `ALARM` are also forwarded by EventBridge.

### Example investigation

```bash
awscurl --service execute-api --region us-east-1 \
  -X POST "$API_URL/analyze" \
  -H 'content-type: application/json' \
  -d '{"scenario":"lambda_failure"}'
```

The example assumes `awscurl` is installed in the operator environment. The response contains an incident ID, severity, summary, observed evidence, possible causes, investigation steps, remediation recommendations, and retrieved runbook source URIs. Use `GET /incidents/{incident_id}` or `GET /incidents` for incident history. Use `PATCH /incidents/{incident_id}/status` with one of `open`, `investigating`, `resolved`, or `closed` to update lifecycle status.

### Remediation sequence

1. `POST /incidents/{incident_id}/remediation` with `{"operation":"reboot_instance","resource_id":"i-..."}` creates a pending request.
2. A human caller with API invoke permissions explicitly posts to `/incidents/{incident_id}/remediation/0/approve`.
3. The Lambda checks the operation allowlist, the configured instance ID allowlist, and `REMEDIATION_ENABLED=true` before calling `ec2:RebootInstances`.
4. The request, approver, timestamp, and outcome are stored on the incident. When execution is disabled, approval is recorded without making the AWS call.

The model only recommends actions. It does not approve or execute them. Keep approval callers tightly controlled with IAM and use a separate operator role for the approval endpoint.

## Security

- API Gateway uses IAM authorization and request throttling.
- Runbooks and incident data are encrypted at rest; AWS service calls use TLS.
- Lambda IAM access is scoped to the incident table, runbook prefix, configured source log groups, selected Bedrock inference profile/Knowledge Base, and configured reboot targets.
- S3 blocks public access. Terraform state uses versioned, encrypted S3 with native locking.
- Request bodies and model reports are schema validated; log payloads are bounded and never treated as executable instructions.
- Common tokens, access keys, ARNs, account numbers, and EC2 instance IDs are redacted from log context before it is sent to the model.
- Application logs avoid raw event payloads and Bedrock prompts. AWS API activity is recorded by the provisioned CloudTrail trail.
- Remediation is false by default, requires an explicit human approval, and only supports rebooting configured instance IDs.

## Tests and validation

```bash
make test
make lint
make terraform-fmt
make terraform-validate
```

Unit tests mock AWS and Bedrock clients. Terraform `validate` requires downloading the providers through `terraform init`; backend initialization can be disabled for local syntax validation by running `terraform init -backend=false` first. Integration tests should only be added or run against a deliberately configured test account.

## Costs

Lambda and API Gateway have request-based charges. CloudWatch log ingestion, retention, and API access logs cost money. Bedrock Runtime and Knowledge Base embeddings/retrieval are usage-based. DynamoDB uses on-demand billing; S3 and S3 Vectors charge for stored data and requests. Keep log retention bounded, avoid oversize prompts, monitor budgets, and check current regional pricing. Production DynamoDB point-in-time recovery and deletion protection are enabled; dev uses lower retention and no PITR.

## Cleanup

Review `terraform destroy` before removing an environment. Archive incident history and runbooks as required. S3 buckets are not force-destroyed and may need their object versions removed intentionally before deletion. Preserve or separately clean the Terraform state backend only after application state is no longer needed.

## Limitations and future improvements

- This project has not been deployed to an AWS account; no AWS resource IDs or deployment outcome are claimed.
- The current app uses API Gateway REST API with AWS IAM auth; an organization may replace this with its approved identity provider or front door.
- The provisioned CloudTrail records multi-Region management events, not S3 or other data events. Add data events selectively if needed because they can add substantial cost and volume.
- EventBridge delivers matching alarm events directly to Lambda using its retry behavior; a dedicated dead-letter queue and idempotency key would improve delivery handling for higher-volume production use.
- Reboot is the only executable remediation. Add operations only with a narrowly defined input schema, independent authorization, and tests.
- The current report schema relies on a model response rather than guaranteed Bedrock structured output; validation rejects malformed output.
- Consider asynchronous analysis for larger event windows, DLQs, separate approval service, retention policies, and richer incident search before high-volume production use.

## License

Released under the MIT License; see [LICENSE](LICENSE).
