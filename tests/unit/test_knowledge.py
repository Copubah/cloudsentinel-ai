from cloudsentinel.knowledge import retrieve_runbooks


def test_s3_fallback_returns_source_cited_relevant_runbook():
    class Body:
        def read(self):
            return b"Lambda timeout troubleshooting and duration metrics"

    class S3:
        def list_objects_v2(self, **kwargs):
            return {"Contents": [{"Key": "runbooks/lambda.md"}, {"Key": "runbooks/other.pdf"}]}

        def get_object(self, **kwargs):
            return {"Body": Body()}

    results = retrieve_runbooks(
        "Lambda timeout duration", knowledge_base_id=None,
        agent_client=None, s3_client=S3(), bucket="runbook-bucket",
    )
    assert results[0]["source"] == "s3://runbook-bucket/runbooks/lambda.md"


def test_bedrock_knowledge_base_retrieve_keeps_source_uri():
    class Agent:
        def retrieve(self, **kwargs):
            return {"retrievalResults": [{"location": {"s3Location": {"uri": "s3://docs/lambda.md"}}, "content": {"text": "Timeout guidance"}}]}

    results = retrieve_runbooks(
        "lambda timeout", knowledge_base_id="kb-123", agent_client=Agent(),
        s3_client=None, bucket=None,
    )
    assert results == [{"source": "s3://docs/lambda.md", "text": "Timeout guidance"}]
