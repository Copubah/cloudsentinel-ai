"""AWS Lambda HTTP entry point."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import boto3
from pydantic import ValidationError

from cloudsentinel.analyzer import analyze_events, fetch_cloudwatch_events
from cloudsentinel.bedrock import analyze_with_bedrock, make_runtime_client
from cloudsentinel.config import Settings
from cloudsentinel.incidents import get_incident, list_incidents, save_incident, update_status
from cloudsentinel.knowledge import retrieve_runbooks
from cloudsentinel.models import AnalyzeRequest, MonitoringEvent, new_incident_id, utc_now
from cloudsentinel.remediation import approve_remediation, request_remediation
from cloudsentinel.scenarios import SCENARIOS

LOG = logging.getLogger(__name__)
LOG.setLevel(logging.INFO)
_ID = re.compile(r"^inc-[a-f0-9]{32}$")
_STATUS = {"open", "investigating", "resolved", "closed"}


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    settings = Settings.from_env()
    if event.get("source") == "aws.cloudwatch" and event.get("detail-type") == "CloudWatch Alarm State Change":
        detail = event.get("detail", {})
        alarm_name = str(detail.get("alarmName", "CloudWatch alarm"))
        state = detail.get("state", {})
        configuration = detail.get("configuration", {})
        metrics = configuration.get("metrics", []) if isinstance(configuration, dict) else []
        metric = metrics[0] if isinstance(metrics, list) and metrics and isinstance(metrics[0], dict) else {}
        metric_stat = metric.get("metricStat", {})
        metric_data = metric_stat.get("metric", {}) if isinstance(metric_stat, dict) else {}
        service = metric_data.get("namespace", "CloudWatch") if isinstance(metric_data, dict) else "CloudWatch"
        state_value = state.get("value", "unknown") if isinstance(state, dict) else str(state)
        state_reason = state.get("reason", "") if isinstance(state, dict) else ""
        message = json.dumps(
            {
                "alarm_name": alarm_name,
                "state": state_value,
                "reason": state_reason,
                "configuration": configuration,
            },
            default=str,
        )
        timestamp = event.get("time")
        timestamp_ms = None
        if timestamp:
            try:
                from datetime import datetime

                timestamp_ms = int(datetime.fromisoformat(str(timestamp).replace("Z", "+00:00")).timestamp() * 1000)
            except ValueError:
                timestamp_ms = None
        request = AnalyzeRequest(
            monitoring_event=MonitoringEvent(
                service=str(service)[:80],
                timestamp=timestamp_ms,
                message=message[:4000],
            )
        )
        item = _analyze(request, settings)
        LOG.info("CloudWatch alarm incident created", extra={"incident_id": item["incident_id"]})
        return {"statusCode": 202, "incident_id": item["incident_id"]}
    method, path = _request_info(event)
    body = _body(event)
    try:
        if method == "POST" and path == "/analyze":
            request = AnalyzeRequest.model_validate(body)
            return _json(201, _analyze(request, settings))
        if method == "GET" and path == "/incidents":
            return _json(200, {"incidents": list_incidents(_table(settings), int((event.get("queryStringParameters") or {}).get("limit", 25)))})
        match = re.fullmatch(r"/incidents/([^/]+)", path)
        if method == "GET" and match and _valid_id(match.group(1)):
            incident = get_incident(_table(settings), match.group(1))
            return _json(200, incident) if incident else _json(404, {"error": "incident_not_found"})
        match = re.fullmatch(r"/incidents/([^/]+)/status", path)
        if method == "PATCH" and match and _valid_id(match.group(1)):
            status = body.get("status")
            if status not in _STATUS:
                return _json(400, {"error": "invalid_status"})
            updated = update_status(_table(settings), match.group(1), status)
            return _json(200, updated) if updated else _json(404, {"error": "incident_not_found"})
        match = re.fullmatch(r"/incidents/([^/]+)/remediation", path)
        if method == "POST" and match and _valid_id(match.group(1)):
            incident = get_incident(_table(settings), match.group(1))
            if not incident:
                return _json(404, {"error": "incident_not_found"})
            operation = body.get("operation")
            resource_id = body.get("resource_id")
            if not isinstance(operation, str) or not isinstance(resource_id, str):
                return _json(400, {"error": "operation_and_resource_id_must_be_strings"})
            LOG.info(
                "Remediation request received",
                extra={"incident_id": match.group(1), "operation": operation[:80]},
            )
            updated = request_remediation(_table(settings), incident, operation, resource_id)
            return _json(202, updated)
        match = re.fullmatch(r"/incidents/([^/]+)/remediation/(\d+)/approve", path)
        if method == "POST" and match and _valid_id(match.group(1)):
            incident = get_incident(_table(settings), match.group(1))
            if not incident:
                return _json(404, {"error": "incident_not_found"})
            identity = event.get("requestContext", {}).get("identity", {})
            approver = identity.get("userArn") or event.get("requestContext", {}).get("authorizer", {}).get("principalId", "unknown")
            LOG.info(
                "Remediation approval attempted",
                extra={"incident_id": match.group(1), "request_index": int(match.group(2)), "approver": str(approver)[:256]},
            )
            ec2 = boto3.client("ec2", region_name=settings.region)
            updated = approve_remediation(
                _table(settings), incident, int(match.group(2)), str(approver),
                enabled=settings.remediation_enabled,
                allowed_instance_ids=settings.allowed_remediation_instance_ids,
                ec2_client=ec2,
            )
            LOG.info(
                "Remediation approval completed",
                extra={
                    "incident_id": match.group(1),
                    "request_index": int(match.group(2)),
                    "status": updated["remediation_approval_status"],
                },
            )
            return _json(200, updated)
        return _json(404, {"error": "route_not_found"})
    except ValidationError as exc:
        return _json(400, {"error": "invalid_request", "details": exc.errors(include_url=False)})
    except ValueError as exc:
        return _json(400, {"error": str(exc)})
    except Exception as exc:
        LOG.exception("Request failed", extra={"error_type": type(exc).__name__})
        return _json(500, {"error": "internal_error", "request_id": getattr(context, "aws_request_id", "local")})


def _analyze(request: AnalyzeRequest, settings: Settings) -> dict[str, Any]:
    if request.scenario:
        scenario = SCENARIOS.get(request.scenario)
        if not scenario:
            raise ValueError("Unknown simulation scenario")
        events = scenario["events"]
        service = request.service or str(scenario["service"])
    elif request.monitoring_event:
        events = [{
            "timestamp": request.monitoring_event.timestamp,
            "message": request.monitoring_event.message,
            "logStreamName": "cloudwatch-alarm-event",
        }]
        service = request.monitoring_event.service
    else:
        if not request.log_group_name or request.start_time is None or request.end_time is None:
            raise ValueError("Provide a scenario or log_group_name with start_time and end_time")
        if request.log_group_name not in settings.allowed_log_group_names:
            raise ValueError("Requested log group is not allowlisted")
        if request.end_time <= request.start_time or request.end_time - request.start_time > 86_400_000:
            raise ValueError("Time range must be positive and no longer than 24 hours")
        events = fetch_cloudwatch_events(
            boto3.client("logs", region_name=settings.region), request.log_group_name,
            request.start_time, request.end_time,
        )
        service = request.service or "CloudWatch"
    context = analyze_events(events, service)
    query = json.dumps(context, ensure_ascii=False)
    agent = boto3.client("bedrock-agent-runtime", region_name=settings.region) if settings.knowledge_base_id else None
    s3 = boto3.client("s3", region_name=settings.region) if settings.runbook_bucket and not settings.knowledge_base_id else None
    runbooks = retrieve_runbooks(
        query, knowledge_base_id=settings.knowledge_base_id, agent_client=agent,
        s3_client=s3, bucket=settings.runbook_bucket,
    )
    runtime = make_runtime_client(boto3.session.Session(), settings.region)
    report = analyze_with_bedrock(runtime, settings.model_id, context, runbooks)
    incident_id = new_incident_id()
    item = {
        "incident_id": incident_id, "created_at": utc_now(), "service": service,
        "severity": report.severity, "incident_summary": report.incident_summary,
        "evidence": report.evidence, "possible_root_causes": report.possible_root_causes,
        "recommended_investigations": report.recommended_investigations,
        "recommended_remediation": report.recommended_remediation,
        "confidence": report.confidence, "runbook_sources": [book["source"] for book in runbooks],
        "status": "open", "remediation_approval_status": "not_requested",
        "raw_event_count": context["event_count"],
    }
    return save_incident(_table(settings), item)


def _table(settings: Settings) -> Any:
    return boto3.resource("dynamodb", region_name=settings.region).Table(settings.incident_table)


def _request_info(event: dict[str, Any]) -> tuple[str, str]:
    context = event.get("requestContext", {})
    if "http" in context:
        return context["http"].get("method", ""), event.get("rawPath", "")
    return event.get("httpMethod", ""), event.get("path", "")


def _body(event: dict[str, Any]) -> dict[str, Any]:
    value = event.get("body")
    if not value:
        return {}
    parsed = json.loads(value) if isinstance(value, str) else value
    if not isinstance(parsed, dict):
        raise ValueError("Request body must be a JSON object")
    return parsed


def _valid_id(value: str) -> bool:
    return bool(_ID.fullmatch(value))


def _json(status: int, body: Any) -> dict[str, Any]:
    return {"statusCode": status, "headers": {"content-type": "application/json", "cache-control": "no-store"}, "body": json.dumps(body, default=str)}
