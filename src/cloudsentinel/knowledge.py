"""Runbook retrieval using Bedrock Knowledge Bases with an S3 lexical fallback."""

from __future__ import annotations

import re
from typing import Any


def retrieve_runbooks(
    query: str, *, knowledge_base_id: str | None, agent_client: Any | None, s3_client: Any | None,
    bucket: str | None,
) -> list[dict[str, str]]:
    if knowledge_base_id and agent_client:
        response = agent_client.retrieve(
            knowledgeBaseId=knowledge_base_id,
            retrievalQuery={"text": query[:2000]},
            retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 4}},
        )
        results = []
        for item in response.get("retrievalResults", []):
            location = item.get("location", {})
            uri = location.get("s3Location", {}).get("uri", "bedrock-knowledge-base")
            results.append({"source": uri, "text": item.get("content", {}).get("text", "")[:5000]})
        return results

    if not (s3_client and bucket):
        return []
    keys = s3_client.list_objects_v2(Bucket=bucket, Prefix="runbooks/").get("Contents", [])
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored: list[tuple[int, dict[str, str]]] = []
    for item in keys[:100]:
        key = item["Key"]
        if not key.lower().endswith((".md", ".txt")):
            continue
        body = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8", "replace")
        score = sum(1 for term in terms if term in body.lower() or term in key.lower())
        if score:
            scored.append((score, {"source": f"s3://{bucket}/{key}", "text": body[:5000]}))
    return [result for _, result in sorted(scored, key=lambda entry: entry[0], reverse=True)[:4]]
