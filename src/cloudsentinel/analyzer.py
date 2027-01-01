"""CloudWatch event retrieval, pattern detection, and incident context creation."""

from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

ERROR_PATTERN = re.compile(
    r"\b(error|exception|timeout|failed|failure|denied|accessdenied|5\d\d|CPUUtilization|alarm)\b|spike|threshold crossed|breaching",
    re.I,
)
SECRET_ASSIGNMENT = re.compile(
    r"(?i)(\b(?:password|passwd|secret|token|authorization|access[_-]?key)\b\s*[:=]\s*)([^\s,;]+)"
)
BEARER_TOKEN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
ARN = re.compile(r"\barn:(?:aws|aws-us-gov|aws-cn):[^\s,;]+")
AWS_ACCESS_KEY = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")
ACCOUNT_ID = re.compile(r"\b\d{12}\b")
EC2_INSTANCE_ID = re.compile(r"\bi-[0-9a-f]{8,17}\b", re.I)


def analyze_events(events: list[dict[str, Any]], service: str | None = None) -> dict[str, Any]:
    selected = [
        {**event, "message": _sanitize_message(str(event.get("message", "")))}
        for event in events
        if ERROR_PATTERN.search(str(event.get("message", "")))
    ]
    counts = Counter(str(event.get("message", ""))[:180] for event in selected)
    return {
        "service": service or "unknown",
        "event_count": len(selected),
        "recurring_patterns": [
            {"pattern": pattern, "count": count}
            for pattern, count in counts.most_common(10)
        ],
        "events": [
            {
                "timestamp": _timestamp(event.get("timestamp")),
                "message": _sanitize_message(str(event.get("message", "")))[:2000],
                "log_stream": str(event.get("logStreamName", ""))[:256],
            }
            for event in selected[:50]
        ],
    }


def _sanitize_message(message: str) -> str:
    message = BEARER_TOKEN.sub("Bearer [REDACTED]", message)
    message = SECRET_ASSIGNMENT.sub(r"\1[REDACTED]", message)
    message = AWS_ACCESS_KEY.sub("[ACCESS_KEY]", message)
    message = ARN.sub("arn:[REDACTED]", message)
    message = EC2_INSTANCE_ID.sub("[INSTANCE_ID]", message)
    return ACCOUNT_ID.sub("[ACCOUNT_ID]", message)


def fetch_cloudwatch_events(
    client: Any, log_group_name: str, start_time: int, end_time: int
) -> list[dict[str, Any]]:
    """Fetch a bounded event window, handling CloudWatch pagination."""
    events: list[dict[str, Any]] = []
    token: str | None = None
    for _ in range(10):
        params: dict[str, Any] = {
            "logGroupName": log_group_name,
            "startTime": start_time,
            "endTime": end_time,
            "limit": 1000,
        }
        if token:
            params["nextToken"] = token
        page = client.filter_log_events(**params)
        events.extend(page.get("events", []))
        next_token = page.get("nextToken")
        if not next_token or next_token == token:
            break
        token = next_token
    return events


def _timestamp(value: Any) -> str:
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=UTC).isoformat()
    except (TypeError, ValueError, OSError):
        return "unknown"
