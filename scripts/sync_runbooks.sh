#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "Usage: $0 <runbook-bucket-name> <knowledge-base-id> <data-source-id>" >&2
  exit 2
fi
bucket_name="$1"
knowledge_base_id="$2"
data_source_id="$3"
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
aws s3 sync "$repo_root/knowledge-base/runbooks" "s3://$bucket_name/runbooks/" \
  --exclude 'README.md' --exclude '*.pyc' --delete
aws bedrock-agent start-ingestion-job \
  --knowledge-base-id "$knowledge_base_id" \
  --data-source-id "$data_source_id"
