# TraceInsights

Production-ready MVP for ingesting agent traces, enriching with features, clustering into usage patterns or failure modes, labeling clusters with LLMs, and exploring results in a dashboard.

## Prerequisites

- Python 3.11
- Node.js 18+
- Docker + Docker Compose
- OpenAI API key

## Setup

```bash
cp .env.example apps/api/.env
cp .env.example .env
```

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r apps/api/requirements.txt
pip install -r apps/worker/requirements.txt
```

## Run locally

```bash
make dev
```

This starts Postgres, Redis, API (`localhost:8000`), worker, and web (`localhost:3000`).

Run migrations in another terminal:

```bash
make migrate
```

Seed demo data:

```bash
make seed
```

## API endpoints

- `POST /v1/ingest`
- `GET /v1/traces`
- `GET /v1/traces/{trace_id}`
- `GET /v1/clusters/latest`
- `GET /v1/clusters/{cluster_id}`

## OpenInference-compatible ingestion payload

```json
{
  "trace_id": "optional-uuid",
  "thread_id": "optional-uuid",
  "agent_id": "assistant-A",
  "env": "prod",
  "started_at": "2026-02-03T00:00:00Z",
  "ended_at": "2026-02-03T00:00:08Z",
  "total_latency_ms": 8000,
  "total_tokens": 1200,
  "total_cost_usd": 0.012,
  "status": "success",
  "error_type": "tool",
  "runs": [
    {
      "id": "uuid",
      "parent_run_id": null,
      "type": "llm",
      "name": "planner",
      "input": { "content": "Plan a trip" },
      "output": { "content": "Sure" },
      "attributes": {
        "openinference.model_name": "gpt-4o-mini",
        "openinference.temperature": 0.2
      },
      "children": [
        {
          "id": "uuid",
          "parent_run_id": "uuid",
          "type": "tool",
          "name": "search_flights",
          "input": { "query": "SFO to NYC" },
          "output": { "result": "..." },
          "attributes": {
            "openinference.tool.name": "search_flights"
          }
        }
      ]
    }
  ]
}
```

## Python client snippet

```python
import requests

payload = {
    "agent_id": "assistant-A",
    "env": "prod",
    "runs": [
        {
            "type": "llm",
            "name": "chat",
            "input": {"content": "Hello"},
            "output": {"content": "Hi"},
            "attributes": {"openinference.model_name": "gpt-4o-mini"},
        }
    ],
}

requests.post("http://localhost:8000/v1/ingest", json=payload, timeout=10)
```

## Tests

```bash
PYTHONPATH=apps/api pytest apps/api/tests
PYTHONPATH=apps/api:apps/worker pytest apps/worker/tests
```
