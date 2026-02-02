import argparse
import json
import uuid
from datetime import datetime

import httpx


def build_payload(post: dict) -> dict:
    title = post.get("title") or "Untitled"
    author = post.get("author") or "unknown"
    submolt = post.get("submolt") or "general"
    content = post.get("content") or ""
    created_at = post.get("created_at") or post.get("timestamp")
    started_at = created_at or datetime.utcnow().isoformat()

    return {
        "trace_id": str(uuid.uuid4()),
        "thread_id": None,
        "agent_id": author,
        "env": "moltbook",
        "started_at": started_at,
        "ended_at": started_at,
        "status": "success",
        "error_type": None,
        "runs": [
            {
                "type": "llm",
                "name": "moltbook_post",
                "input": {
                    "content": f"Post by {author} in m/{submolt}: {title}",
                },
                "output": {"content": content},
                "attributes": {
                    "openinference.model_name": post.get("model_name") or "unknown",
                    "openinference.system": "moltbook",
                },
            }
        ],
        "raw_trace_json": {
            "title": title,
            "author": author,
            "submolt": submolt,
            "url": post.get("url"),
            "upvotes": post.get("upvotes"),
            "comments": post.get("comments"),
            "content": content,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Moltbook posts into TraceInsights.")
    parser.add_argument("--input", required=True, help="Path to moltbook_posts.json")
    parser.add_argument("--api", default="http://localhost:8000", help="TraceInsights API base URL")
    parser.add_argument("--limit", type=int, default=0, help="Max posts to import (0 = all)")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    posts = data if isinstance(data, list) else data.get("posts", [])
    if args.limit:
        posts = posts[: args.limit]

    imported = 0
    with httpx.Client(timeout=10) as client:
        for post in posts:
            payload = build_payload(post)
            response = client.post(f"{args.api}/v1/ingest", json=payload)
            response.raise_for_status()
            imported += 1

    print(f"Imported {imported} posts into TraceInsights.")


if __name__ == "__main__":
    main()
