import uuid

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_ingest_endpoint():
    payload = {
        "agent_id": "test-agent",
        "env": "test",
        "runs": [
            {
                "name": "root",
                "type": "llm",
                "input": {"content": "Hello"},
                "output": {"content": "Hi"},
                "attributes": {"openinference.model_name": "gpt-4o-mini"},
            }
        ],
    }
    response = client.post("/v1/ingest", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "trace_id" in data
