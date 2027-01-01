import json

import pytest
from botocore.exceptions import ClientError

from cloudsentinel.bedrock import analyze_with_bedrock
from cloudsentinel.models import AnalysisReport

VALID = {
    "incident_summary": "Lambda timed out.",
    "severity": "high",
    "possible_root_causes": ["The configured timeout may be too short."],
    "evidence": ["Observed Task timed out after 3 seconds."],
    "recommended_investigations": ["Review duration metrics."],
    "recommended_remediation": ["Measure downstream latency before changing timeout."],
    "confidence": "medium",
}


class Client:
    def __init__(self, contents):
        self.contents = contents
        self.calls = 0

    def converse(self, **kwargs):
        self.calls += 1
        value = self.contents.pop(0)
        if isinstance(value, Exception):
            raise value
        return {"output": {"message": {"content": [{"text": value}]}}}


def test_bedrock_response_is_validated():
    client = Client([json.dumps(VALID)])
    result = analyze_with_bedrock(
        client, "model", {"events": [{"message": "Observed Task timed out after 3 seconds."}]}, [], sleep=lambda _: None
    )
    assert isinstance(result, AnalysisReport)
    assert result.severity == "high"


def test_bedrock_retries_throttling():
    error = ClientError({"Error": {"Code": "ThrottlingException", "Message": "slow"}}, "Converse")
    client = Client([error, json.dumps(VALID)])
    result = analyze_with_bedrock(
        client, "model", {"events": [{"message": "Observed Task timed out after 3 seconds."}]}, [], sleep=lambda _: None
    )
    assert result.incident_summary == VALID["incident_summary"]
    assert client.calls == 2


def test_invalid_model_output_is_rejected():
    invalid = {**VALID, "severity": "panic"}
    with pytest.raises(RuntimeError, match="unusable"):
        analyze_with_bedrock(Client([json.dumps(invalid)]), "model", {}, [], sleep=lambda _: None)


def test_unobserved_evidence_is_rejected():
    invented = {**VALID, "evidence": ["Database CPU was 100 percent"]}
    with pytest.raises(RuntimeError, match="unusable"):
        analyze_with_bedrock(
            Client([json.dumps(invented)]), "model", {"events": [{"message": "Task timed out"}]}, [], sleep=lambda _: None
        )
