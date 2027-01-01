"""Validated request and incident data models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MonitoringEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service: str = Field(min_length=1, max_length=80)
    timestamp: int | None = Field(default=None, ge=0)
    message: str = Field(min_length=1, max_length=4000)


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: str | None = Field(default=None, min_length=1, max_length=80)
    log_group_name: str | None = Field(default=None, min_length=1, max_length=512)
    start_time: int | None = Field(default=None, ge=0)
    end_time: int | None = Field(default=None, ge=0)
    service: str | None = Field(default=None, max_length=80)
    monitoring_event: MonitoringEvent | None = None

    @model_validator(mode="after")
    def validate_source(self) -> "AnalyzeRequest":
        sources = int(self.scenario is not None) + int(self.monitoring_event is not None) + int(self.log_group_name is not None)
        if sources != 1:
            raise ValueError("provide exactly one of scenario, monitoring_event, or a CloudWatch log group")
        return self


class AnalysisReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    incident_summary: str = Field(min_length=1, max_length=4000)
    severity: Literal["critical", "high", "medium", "low", "informational"]
    possible_root_causes: list[str] = Field(max_length=12)
    evidence: list[str] = Field(max_length=30)
    recommended_investigations: list[str] = Field(max_length=12)
    recommended_remediation: list[str] = Field(max_length=12)
    confidence: Literal["low", "medium", "high"]


def new_incident_id() -> str:
    return f"inc-{uuid4().hex}"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()
