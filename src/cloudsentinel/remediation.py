"""Two-step, allowlisted human approval for EC2 reboot remediation."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import ClientError

from cloudsentinel.models import utc_now

ALLOWED_OPERATIONS = {"reboot_instance"}


def request_remediation(table: Any, incident: dict[str, Any], operation: str, resource_id: str) -> dict[str, Any]:
    if not isinstance(operation, str) or not isinstance(resource_id, str):
        raise ValueError("operation and resource_id must be strings")
    operation = operation[:80]
    resource_id = resource_id[:256]
    request_status = "pending_approval" if operation in ALLOWED_OPERATIONS else "rejected_by_policy"
    request = {
        "operation": operation,
        "resource_id": resource_id,
        "status": request_status,
        "requested_at": utc_now(),
    }
    response = table.update_item(
        Key={"incident_id": incident["incident_id"]},
        UpdateExpression=(
            "SET remediation_requests = list_append(if_not_exists(remediation_requests, :empty), :request), "
            "remediation_approval_status = :status, updated_at = :updated"
        ),
        ConditionExpression="attribute_exists(incident_id)",
        ExpressionAttributeValues={
            ":empty": [], ":request": [request], ":status": request_status, ":updated": utc_now()
        },
        ReturnValues="ALL_NEW",
    )
    return response.get(
        "Attributes",
        {
            **incident,
            "remediation_requests": [*incident.get("remediation_requests", []), request],
            "remediation_approval_status": request_status,
        },
    )


def approve_remediation(
    table: Any, incident: dict[str, Any], request_index: int, approver: str,
    *, enabled: bool, allowed_instance_ids: tuple[str, ...], ec2_client: Any,
) -> dict[str, Any]:
    requests = list(incident.get("remediation_requests", []))
    if request_index < 0 or request_index >= len(requests):
        raise ValueError("Remediation request does not exist")
    request = dict(requests[request_index])
    claim_time = utc_now()
    try:
        table.update_item(
            Key={"incident_id": incident["incident_id"]},
            UpdateExpression=(
                f"SET #requests[{request_index}].#status = :approving, "
                f"#requests[{request_index}].approved_by = :approver, "
                f"#requests[{request_index}].approved_at = :approved_at, "
                "remediation_approval_status = :approving, updated_at = :updated"
            ),
            ConditionExpression=f"#requests[{request_index}].#status = :pending",
            ExpressionAttributeNames={"#requests": "remediation_requests", "#status": "status"},
            ExpressionAttributeValues={
                ":approving": "approving", ":pending": "pending_approval",
                ":approver": approver[:256], ":approved_at": claim_time, ":updated": claim_time,
            },
        )
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            raise ValueError("Remediation request is not awaiting approval") from exc
        raise
    request["approved_by"] = approver[:256]
    request["approved_at"] = claim_time
    if not enabled:
        request["status"] = "approved_execution_disabled"
    elif request.get("operation") != "reboot_instance" or request.get("resource_id") not in allowed_instance_ids:
        request["status"] = "rejected_by_policy"
    else:
        try:
            ec2_client.reboot_instances(InstanceIds=[request["resource_id"]])
            request["status"] = "executed"
            request["executed_at"] = utc_now()
        except Exception as exc:  # result is recorded without leaking AWS response data
            request["status"] = "execution_failed"
            request["error_type"] = type(exc).__name__
    response = table.update_item(
        Key={"incident_id": incident["incident_id"]},
        UpdateExpression=(
            f"SET #requests[{request_index}] = :request, remediation_approval_status = :status, "
            "remediation_audit = list_append(if_not_exists(remediation_audit, :empty), :audit), updated_at = :updated"
        ),
        ConditionExpression=f"#requests[{request_index}].#status = :approving",
        ExpressionAttributeNames={"#requests": "remediation_requests", "#status": "status"},
        ExpressionAttributeValues={
            ":request": request, ":status": request["status"], ":empty": [], ":audit": [request],
            ":approving": "approving", ":updated": utc_now(),
        },
        ReturnValues="ALL_NEW",
    )
    requests[request_index] = request
    fallback = {
        **incident,
        "remediation_requests": requests,
        "remediation_approval_status": request["status"],
        "remediation_audit": [*incident.get("remediation_audit", []), request],
    }
    return response.get("Attributes", fallback)
