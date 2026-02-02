import argparse
import json
import time
from pathlib import Path
from typing import Dict, Any, List

import httpx

from import_moltbook import build_payload


def load_state(state_path: Path) -> Dict[str, Any]:
    if not state_path.exists():
        return {"seen_ids": []}
    return json.loads(state_path.read_text(encoding="utf-8"))


def save_state(state_path: Path, state: Dict[str, Any]) -> None:
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def fetch_posts(feed_url: str | None, input_path: Path | None) -> List[Dict[str, Any]]:
    if feed_url:
        response = httpx.get(feed_url, timeout=20)
        response.raise_for_status()
        data = response.json()
    elif input_path:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    else:
        raise ValueError("Provide either --feed-url or --input.")
    return data if isinstance(data, list) else data.get("posts", [])


def post_id(post: Dict[str, Any]) -> str:
    return str(post.get("id") or post.get("url") or post.get("title") or "")


def poll_loop(
    api_base: str,
    feed_url: str | None,
    input_path: Path | None,
    state_path: Path,
    interval_seconds: int,
) -> None:
    while True:
        state = load_state(state_path)
        seen_ids = set(state.get("seen_ids", []))
        posts = fetch_posts(feed_url, input_path)
        new_posts = [post for post in posts if post_id(post) and post_id(post) not in seen_ids]

        if new_posts:
            with httpx.Client(timeout=15) as client:
                for post in new_posts:
                    payload = build_payload(post)
                    response = client.post(f"{api_base}/v1/ingest", json=payload)
                    response.raise_for_status()
                    seen_ids.add(post_id(post))

            state["seen_ids"] = list(seen_ids)[-5000:]
            save_state(state_path, state)
            print(f"Imported {len(new_posts)} new posts.")
        else:
            print("No new posts.")

        time.sleep(interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Poll Moltbook feed and ingest new posts.")
    parser.add_argument("--api", default="http://localhost:8000", help="TraceInsights API base URL")
    parser.add_argument("--feed-url", default="", help="Moltbook feed URL returning JSON")
    parser.add_argument("--input", default="", help="Local moltbook_posts.json path")
    parser.add_argument("--state", default=".moltbook_state.json", help="State file path")
    parser.add_argument("--interval", type=int, default=600, help="Polling interval seconds")
    args = parser.parse_args()

    feed_url = args.feed_url or None
    input_path = Path(args.input) if args.input else None
    state_path = Path(args.state)

    poll_loop(
        api_base=args.api,
        feed_url=feed_url,
        input_path=input_path,
        state_path=state_path,
        interval_seconds=max(300, args.interval),
    )


if __name__ == "__main__":
    main()
