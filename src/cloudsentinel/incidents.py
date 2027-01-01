"""DynamoDB incident persistence and lifecycle operations."""

from __future__ import annotations

from typing import Any

from boto3.dynamodb.conditions import Key

from cloudsentinel.models import utc_now


def save_incident(table: Any, incident: dict[str, Any]) -> dict[str, Any]:
    item = {"record_type": "INCIDENT", **incident, "updated_at": utc_now()}
    table.put_item(Item=item)
    return item


def get_incident(table: Any, incident_id: str) -> dict[str, Any] | None:
    return table.get_item(Key={"incident_id": incident_id}, ConsistentRead=True).get("Item")


def list_incidents(table: Any, limit: int = 25) -> list[dict[str, Any]]:
    response = table.query(
        IndexName="record_type-created_at-index",
        KeyConditionExpression=Key("record_type").eq("INCIDENT"),
        ScanIndexForward=False,
        Limit=min(max(limit, 1), 100),
    )
    return response.get("Items", [])


def update_status(table: Any, incident_id: str, status: str) -> dict[str, Any] | None:
    response = table.update_item(
        Key={"incident_id": incident_id},
        UpdateExpression="SET #status = :status, updated_at = :updated",
        ConditionExpression="attribute_exists(incident_id)",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":status": status, ":updated": utc_now()},
        ReturnValues="ALL_NEW",
    )
    return response.get("Attributes")
