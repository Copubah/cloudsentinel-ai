"""Synthetic incidents used for development and deterministic demonstrations."""

from __future__ import annotations

SCENARIOS: dict[str, dict[str, object]] = {
    "ec2_cpu_spike": {
        "service": "EC2",
        "events": [{"timestamp": 1800000000000, "message": "CPUUtilization reached 96% for 10 minutes on i-example"}],
    },
    "rds_timeout": {
        "service": "RDS",
        "events": [{"timestamp": 1800000000000, "message": "Database connection timeout after 30 seconds; connection pool exhausted"}],
    },
    "lambda_failure": {
        "service": "Lambda",
        "events": [
            {"timestamp": 1800000000000, "message": "ERROR Task timed out after 3.00 seconds"},
            {"timestamp": 1800000001000, "message": "Task timed out after 3.00 seconds"},
        ],
    },
    "api_5xx": {
        "service": "API Gateway",
        "events": [{"timestamp": 1800000000000, "message": "Elevated 502 and 504 responses from integration"}],
    },
    "cloudtrail_suspicious": {
        "service": "CloudTrail/IAM",
        "events": [{"timestamp": 1800000000000, "message": "AccessDenied: unusual AssumeRole attempts from an unrecognized principal"}],
    },
}
