import json
from types import SimpleNamespace
from unittest.mock import Mock

from cloudsentinel import handler
from cloudsentinel.models import AnalyzeRequest


def test_unknown_scenario_is_rejected_without_aws_calls(monkeypatch):
    monkeypatch.setenv("INCIDENT_TABLE_NAME", "table")
    event = {"httpMethod": "POST", "path": "/analyze", "body": json.dumps({"scenario": "nope"})}
    result = handler.lambda_handler(event, SimpleNamespace(aws_request_id="request"))
    assert result["statusCode"] == 400
    assert json.loads(result["body"])["error"] == "Unknown simulation scenario"


def test_invalid_status_is_rejected(monkeypatch):
    monkeypatch.setattr(handler, "get_incident", lambda table, incident_id: {"incident_id": incident_id})
    event = {"httpMethod": "PATCH", "path": "/incidents/inc-" + "a" * 32 + "/status", "body": '{"status":"banana"}'}
    result = handler.lambda_handler(event, SimpleNamespace())
    assert result["statusCode"] == 400
    assert json.loads(result["body"])["error"] == "invalid_status"


def test_incident_id_path_is_validated_before_table_lookup(monkeypatch):
    table_lookup = Mock(side_effect=AssertionError("must not query"))
    monkeypatch.setattr(handler, "_table", table_lookup)
    event = {"httpMethod": "GET", "path": "/incidents/not-valid"}
    result = handler.lambda_handler(event, SimpleNamespace())
    assert result["statusCode"] == 404
    table_lookup.assert_not_called()


def test_live_log_group_must_be_allowlisted(monkeypatch):
    from cloudsentinel.config import Settings
    from cloudsentinel.models import AnalyzeRequest

    monkeypatch.setenv("ALLOWED_LOG_GROUP_NAMES", "/approved/group")
    settings = Settings.from_env()
    request = AnalyzeRequest(log_group_name="/other/group", start_time=1000, end_time=2000)
    try:
        handler._analyze(request, settings)
    except ValueError as exc:
        assert "not allowlisted" in str(exc)
    else:
        raise AssertionError("a non-allowlisted log group should be rejected")


def test_analyze_request_accepts_one_monitoring_event_source():
    request = AnalyzeRequest.model_validate({
        "monitoring_event": {
            "service": "AWS/EC2",
            "timestamp": 1800000000000,
            "message": "ALARM: CPUUtilization threshold crossed",
        }
    })
    assert request.monitoring_event.service == "AWS/EC2"


def test_analyze_request_rejects_ambiguous_sources():
    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError, match="exactly one"):
        AnalyzeRequest.model_validate({
            "scenario": "lambda_failure",
            "monitoring_event": {"service": "Lambda", "message": "ALARM"},
        })
