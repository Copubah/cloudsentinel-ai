"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    region: str
    incident_table: str
    runbook_bucket: str
    model_id: str
    knowledge_base_id: str | None
    remediation_enabled: bool
    log_group_name: str | None
    allowed_remediation_instance_ids: tuple[str, ...]
    allowed_log_group_names: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            region=os.getenv("AWS_REGION", "us-east-1"),
            incident_table=os.getenv("INCIDENT_TABLE_NAME", "cloudsentinel-dev-incidents"),
            runbook_bucket=os.getenv("RUNBOOK_BUCKET_NAME", ""),
            model_id=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-5-5"),
            knowledge_base_id=os.getenv("BEDROCK_KNOWLEDGE_BASE_ID") or None,
            remediation_enabled=os.getenv("REMEDIATION_ENABLED", "false").lower() == "true",
            log_group_name=os.getenv("LOG_GROUP_NAME") or None,
            allowed_remediation_instance_ids=tuple(
                value.strip()
                for value in os.getenv("ALLOWED_REMEDIATION_INSTANCE_IDS", "").split(",")
                if value.strip()
            ),
            allowed_log_group_names=tuple(
                value.strip()
                for value in os.getenv("ALLOWED_LOG_GROUP_NAMES", "").split(",")
                if value.strip()
            ),
        )
