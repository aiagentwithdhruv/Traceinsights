from typing import List, Dict, Any, Tuple
from uuid import uuid4

from .redaction import redact_value


def assign_run_ids(runs: List[Dict[str, Any]]) -> None:
    for run in runs:
        if not run.get("id"):
            run["id"] = uuid4()
        children = run.get("children") or []
        assign_run_ids(children)

def flatten_runs(runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    flat: List[Dict[str, Any]] = []
    stack = [(run, None) for run in runs]
    while stack:
        run, parent_id = stack.pop()
        children = run.get("children") or []
        for child in children:
            stack.append((child, run.get("id")))
        run_copy = dict(run)
        run_copy.pop("children", None)
        if parent_id and not run_copy.get("parent_run_id"):
            run_copy["parent_run_id"] = parent_id
        flat.append(run_copy)
    return flat


def build_trace_narrative(runs: List[Dict[str, Any]]) -> Tuple[str, List[str]]:
    tool_names: List[str] = []
    error_texts: List[str] = []
    intents: List[str] = []
    for run in runs:
        run_type = run.get("type", "other")
        name = run.get("name", "")
        if run_type == "tool":
            tool_names.append(name)
        if run_type == "llm":
            input_msg = run.get("input") or {}
            if isinstance(input_msg, dict):
                content = input_msg.get("content") or input_msg.get("input") or ""
                if isinstance(content, str) and content:
                    intents.append(content[:200])
        output = run.get("output") or {}
        if isinstance(output, dict) and output.get("error"):
            error_texts.append(str(output.get("error"))[:200])

    summary = "User intent: "
    summary += intents[0] if intents else "N/A"
    summary += ". Tools: " + (", ".join(tool_names[:5]) if tool_names else "none")
    if error_texts:
        summary += ". Errors: " + "; ".join(error_texts[:3])
    return summary, tool_names


def redact_runs(runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [redact_value(run) for run in runs]
