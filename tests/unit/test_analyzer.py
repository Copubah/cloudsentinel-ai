from cloudsentinel.analyzer import analyze_events, fetch_cloudwatch_events
from cloudsentinel.scenarios import SCENARIOS


def test_all_simulated_scenarios_produce_incident_evidence():
    for scenario in SCENARIOS.values():
        context = analyze_events(scenario["events"], scenario["service"])
        assert context["event_count"] >= 1
        assert context["events"][0]["timestamp"].endswith("+00:00")


def test_recurring_failures_are_counted():
    events = [
        {"timestamp": 1000, "message": "ERROR task timeout"},
        {"timestamp": 2000, "message": "ERROR task timeout"},
    ]
    context = analyze_events(events, "Lambda")
    assert context["event_count"] == 2
    assert context["recurring_patterns"][0]["count"] == 2


def test_sensitive_log_values_are_redacted_before_context_is_built():
    context = analyze_events(
        [{
            "message": (
                "ERROR password=hunter2 Authorization: Bearer eyJabc AKIA1234567890ABCDEF "
                "account 123456789012 instance i-0123456789abcdef0 "
                "arn:aws:iam::123456789012:role/secret"
            )
        }],
        "CloudTrail",
    )
    message = context["events"][0]["message"]
    assert "hunter2" not in message
    assert "eyJabc" not in message
    assert "AKIA1234567890ABCDEF" not in message
    assert "123456789012" not in message
    assert "i-0123456789abcdef0" not in message
    assert "arn:aws" not in message


def test_cloudwatch_pagination_is_bounded_and_follows_token():
    class Client:
        calls = 0

        def filter_log_events(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return {"events": [{"message": "ERROR one"}], "nextToken": "next"}
            assert kwargs["nextToken"] == "next"
            return {"events": [{"message": "ERROR two"}]}

    client = Client()
    assert len(fetch_cloudwatch_events(client, "/app", 1, 2)) == 2
    assert client.calls == 2
