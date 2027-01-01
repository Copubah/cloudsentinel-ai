from unittest.mock import Mock

import pytest

from cloudsentinel.incidents import get_incident, list_incidents, save_incident, update_status
from cloudsentinel.remediation import approve_remediation, request_remediation


def test_incident_save_and_retrieval():
    table = Mock()
    item = save_incident(table, {"incident_id": "inc-test", "status": "open"})
    assert item["record_type"] == "INCIDENT"
    assert "updated_at" in item
    table.put_item.assert_called_once_with(Item=item)
    table.get_item.return_value = {"Item": item}
    assert get_incident(table, "inc-test") == item


def test_status_update_uses_condition_to_avoid_creating_incident():
    table = Mock()
    table.update_item.return_value = {"Attributes": {"incident_id": "inc-test", "status": "resolved"}}
    assert update_status(table, "inc-test", "resolved")["status"] == "resolved"
    assert "attribute_exists" in table.update_item.call_args.kwargs["ConditionExpression"]


def test_incident_list_uses_newest_first_query_index():
    table = Mock()
    table.query.return_value = {"Items": [{"incident_id": "inc-new"}]}
    assert list_incidents(table, 10)[0]["incident_id"] == "inc-new"
    assert table.query.call_args.kwargs["IndexName"] == "record_type-created_at-index"
    assert table.query.call_args.kwargs["ScanIndexForward"] is False


def test_remediation_requires_allowlist_and_explicit_enablement():
    table = Mock()
    incident = {"incident_id": "inc-test"}
    request_remediation(table, incident, "run_shell_command", "")
    assert table.update_item.call_args.kwargs["ExpressionAttributeValues"][":status"] == "rejected_by_policy"
    table.update_item.return_value = {
        "Attributes": {
            "incident_id": "inc-test",
            "remediation_requests": [{"operation": "reboot_instance", "resource_id": "i-abc123", "status": "pending_approval"}],
        }
    }
    incident = request_remediation(table, incident, "reboot_instance", "i-abc123")
    ec2 = Mock()
    table.update_item.side_effect = [None, {"Attributes": {"incident_id": "inc-test"}}]
    result = approve_remediation(
        table, incident, 0, "operator", enabled=False,
        allowed_instance_ids=("i-abc123",), ec2_client=ec2,
    )
    assert table.update_item.call_args.kwargs["ExpressionAttributeValues"][":request"]["status"] == "approved_execution_disabled"
    ec2.reboot_instances.assert_not_called()


def test_remediation_reboot_runs_only_for_configured_instance():
    table = Mock()
    table.update_item.return_value = {
        "Attributes": {
            "incident_id": "inc-test",
            "remediation_requests": [{"operation": "reboot_instance", "resource_id": "i-abc123", "status": "pending_approval"}],
        }
    }
    incident = request_remediation(table, {"incident_id": "inc-test"}, "reboot_instance", "i-abc123")
    ec2 = Mock()
    table.update_item.side_effect = [None, {"Attributes": {"incident_id": "inc-test"}}]
    result = approve_remediation(
        table, incident, 0, "arn:aws:iam::123456789012:user/operator", enabled=True,
        allowed_instance_ids=("i-abc123",), ec2_client=ec2,
    )
    ec2.reboot_instances.assert_called_once_with(InstanceIds=["i-abc123"])
    assert table.update_item.call_args.kwargs["ExpressionAttributeValues"][":request"]["status"] == "executed"


def test_duplicate_approval_cannot_claim_a_request_twice():
    from botocore.exceptions import ClientError

    table = Mock()
    table.update_item.side_effect = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException", "Message": "condition failed"}}, "UpdateItem"
    )
    incident = {
        "incident_id": "inc-test",
        "remediation_requests": [{"operation": "reboot_instance", "resource_id": "i-abc123", "status": "pending_approval"}],
    }
    ec2 = Mock()
    with pytest.raises(ValueError, match="not awaiting approval"):
        approve_remediation(
            table, incident, 0, "operator", enabled=True,
            allowed_instance_ids=("i-abc123",), ec2_client=ec2,
        )
    ec2.reboot_instances.assert_not_called()
