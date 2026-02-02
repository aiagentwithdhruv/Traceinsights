import random
import uuid
from datetime import datetime, timedelta

from app.db import SessionLocal
from app import models, crud


CLUSTERS = [
    ("Memory overflow", "tool", ["memory_store", "vector_db"]),
    ("Tool auth failure", "tool", ["slack_api", "github_api"]),
    ("Retrieval misses", "retrieval", ["search", "docs_index"]),
    ("Rate limit", "tool", ["openai_api", "payment_api"]),
    ("Long latency", "llm", ["llm_core"]),
    ("Bad prompt", "llm", ["llm_core"]),
    ("Timeouts", "timeout", ["http_client"]),
    ("Schema mismatch", "tool", ["db_writer"]),
    ("Hallucination", "llm", ["llm_core"]),
    ("Chain errors", "unknown", ["planner"]),
]


def make_runs(theme: str, run_type: str, tools):
    run_id = uuid.uuid4()
    return [
        {
            "id": run_id,
            "type": "llm",
            "name": "agent_call",
            "input": {"content": f"User asks about {theme}"},
            "output": {"content": "Response"},
            "attributes": {"openinference.model_name": "gpt-4o-mini"},
        },
        {
            "id": uuid.uuid4(),
            "parent_run_id": run_id,
            "type": run_type,
            "name": tools[0],
            "input": {"query": theme},
            "output": {"error": f"{theme} error"} if run_type in ["tool", "retrieval"] else {},
            "attributes": {},
        },
    ]


def main():
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        for i in range(200):
            theme, error_type, tools = random.choice(CLUSTERS)
            trace_id = uuid.uuid4()
            started_at = now - timedelta(hours=random.randint(0, 200))
            trace = models.Trace(
                id=trace_id,
                agent_id="demo-agent",
                env="demo",
                started_at=started_at,
                ended_at=started_at + timedelta(seconds=random.randint(1, 120)),
                total_latency_ms=random.randint(50, 5000),
                total_tokens=random.randint(100, 2000),
                total_cost_usd=random.random() * 0.02,
                status="fail" if error_type else "success",
                error_type=error_type,
                raw_trace_json={"theme": theme, "runs": []},
            )
            db.add(trace)
            db.flush()
            runs = make_runs(theme, "tool" if error_type == "tool" else "retrieval", tools)
            crud.create_runs(db, trace_id, runs)
            summary = f"{theme} observed during trace {trace_id}"
            embedding = [random.random() for _ in range(1536)]
            crud.upsert_trace_feature(
                db,
                trace_id,
                summary=summary,
                embedding=embedding,
                frustration_score=random.random(),
                top_tools=tools,
                retrieval_count=random.randint(0, 3),
                tool_error_count=random.randint(0, 2),
            )
        db.commit()
        print("Generated demo data.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
