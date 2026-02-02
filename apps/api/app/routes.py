import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from . import crud, schemas, models
from .db import get_db
from .redaction import redact_payload
from .trace_processing import flatten_runs, redact_runs, assign_run_ids
from .celery_app import celery_app


router = APIRouter()


@router.post("/v1/ingest")
def ingest_trace(payload: schemas.IngestPayload, db: Session = Depends(get_db)):
    trace_id = payload.trace_id or uuid.uuid4()
    thread_id = crud.create_thread_if_missing(db, payload.thread_id)
    runs = [run.model_dump() for run in payload.runs]
    assign_run_ids(runs)
    flat_runs = flatten_runs(runs)
    redacted_runs = redact_runs(flat_runs)
    redacted_payload = redact_payload(payload.model_dump())
    trace = crud.create_trace(
        db,
        trace_id=trace_id,
        payload={
            **payload.model_dump(),
            "thread_id": thread_id,
        },
        raw_trace_json=redacted_payload.get("raw_trace_json") or {"runs": redacted_runs},
    )
    db.flush()
    crud.create_runs(db, trace_id, redacted_runs)
    db.commit()
    celery_app.send_task("worker.tasks.summarize_and_embed_trace", args=[str(trace_id)])
    celery_app.send_task("worker.tasks.compute_attributes", args=[str(trace_id)])
    return {"trace_id": trace.id}


@router.get("/v1/traces")
def list_traces(
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    agent_id: Optional[str] = None,
    env: Optional[str] = None,
    status: Optional[str] = None,
    error_type: Optional[str] = None,
    thread_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    traces = crud.list_traces(db, start, end, agent_id, env, status, error_type, thread_id, search)
    return traces


@router.get("/v1/traces/{trace_id}")
def get_trace(trace_id: uuid.UUID, db: Session = Depends(get_db)):
    detail = crud.get_trace_detail(db, trace_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Trace not found")
    return detail


@router.get("/v1/clusters/latest")
def latest_clusters(env: Optional[str] = None, db: Session = Depends(get_db)):
    cluster_ids = crud.latest_cluster_ids(db)
    if not cluster_ids:
        return {"clusters": [], "total_traces": 0, "window_days": 7}
    window_days = 7
    window_start = datetime.utcnow() - timedelta(days=window_days)
    clusters = []
    total_query = db.query(models.Trace).filter(models.Trace.started_at >= window_start)
    if env:
        total_query = total_query.filter(models.Trace.env == env)
    total_traces = total_query.count()
    for cluster_id in cluster_ids:
        label = db.get(models.ClusterLabel, cluster_id)
        aggregates = crud.fetch_cluster_aggregates(db, cluster_id, window_days, env=env)
        member_rows = (
            db.query(models.Trace, models.TraceFeature)
            .join(models.ClusterMember, models.ClusterMember.trace_id == models.Trace.id)
            .join(models.TraceFeature, models.TraceFeature.trace_id == models.Trace.id, isouter=True)
            .filter(models.ClusterMember.cluster_id == cluster_id)
            .all()
        )
        if env:
            member_rows = [row for row in member_rows if row[0].env == env]
        tool_counts = {}
        error_counts = {}
        for trace, feature in member_rows:
            if feature and feature.top_tools:
                for tool in feature.top_tools:
                    tool_counts[tool] = tool_counts.get(tool, 0) + 1
            if trace.error_type:
                error_counts[trace.error_type] = error_counts.get(trace.error_type, 0) + 1
        top_tools = sorted(tool_counts, key=tool_counts.get, reverse=True)[:3]
        top_errors = sorted(error_counts, key=error_counts.get, reverse=True)[:3]
        clusters.append(
            {
                "cluster_id": cluster_id,
                "title": label.title if label else "Unlabeled",
                "description": label.description if label else None,
                "percent_of_total": aggregates["percent_of_total"],
                "success_rate": aggregates["success_rate"],
                "avg_latency": aggregates["avg_latency"],
                "avg_cost": aggregates["avg_cost"],
                "top_tools": top_tools,
                "top_error_types": top_errors,
                "keywords": label.top_keywords if label and label.top_keywords else [],
                "recommended_actions": label.recommended_actions if label and label.recommended_actions else [],
                "member_count": len(member_rows),
            }
        )
    return {
        "clusters": clusters,
        "total_traces": total_traces,
        "window_days": window_days,
    }


@router.get("/v1/clusters/{cluster_id}")
def cluster_detail(cluster_id: uuid.UUID, db: Session = Depends(get_db)):
    cluster = db.get(models.Cluster, cluster_id)
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    label = db.get(models.ClusterLabel, cluster_id)
    members = (
        db.query(models.Trace, models.TraceFeature)
        .join(models.ClusterMember, models.ClusterMember.trace_id == models.Trace.id)
        .join(models.TraceFeature, models.TraceFeature.trace_id == models.Trace.id, isouter=True)
        .filter(models.ClusterMember.cluster_id == cluster_id)
        .limit(200)
        .all()
    )
    member_list = []
    for trace, feature in members:
        member_list.append(
            {
                "id": trace.id,
                "thread_id": trace.thread_id,
                "agent_id": trace.agent_id,
                "env": trace.env,
                "started_at": trace.started_at,
                "ended_at": trace.ended_at,
                "total_latency_ms": trace.total_latency_ms,
                "total_tokens": trace.total_tokens,
                "total_cost_usd": trace.total_cost_usd,
                "status": trace.status,
                "error_type": trace.error_type,
                "summary": feature.summary if feature else None,
                "frustration_score": feature.frustration_score if feature else None,
            }
        )
    tool_counts = {}
    error_counts = {}
    for member in member_list:
        if member.get("error_type"):
            error_counts[member["error_type"]] = error_counts.get(member["error_type"], 0) + 1
    for trace, feature in members:
        if feature and feature.top_tools:
            for tool in feature.top_tools:
                tool_counts[tool] = tool_counts.get(tool, 0) + 1
    top_tools = sorted(tool_counts, key=tool_counts.get, reverse=True)[:5]
    top_errors = sorted(error_counts, key=error_counts.get, reverse=True)[:5]
    tool_count_list = [{"name": tool, "count": tool_counts[tool]} for tool in top_tools]
    error_count_list = [{"name": err, "count": error_counts[err]} for err in top_errors]
    aggregates = crud.fetch_cluster_aggregates(db, cluster_id, 7)
    return {
        "id": cluster_id,
        "title": label.title if label else "Unlabeled",
        "description": label.description if label else None,
        "recommended_actions": label.recommended_actions if label and label.recommended_actions else [],
        "examples": label.examples if label and label.examples else [],
        "aggregates": {
            "percent_of_total": aggregates["percent_of_total"],
            "success_rate": aggregates["success_rate"],
            "avg_latency": aggregates["avg_latency"],
            "avg_cost": aggregates["avg_cost"],
            "top_tools": top_tools,
            "top_error_types": top_errors,
            "tool_counts": tool_count_list,
            "error_counts": error_count_list,
        },
        "members": member_list,
    }


@router.get("/v1/agents/top")
def top_agents(
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    env: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Trace.agent_id, func.count(models.Trace.id)).group_by(models.Trace.agent_id)
    if start:
        query = query.filter(models.Trace.started_at >= start)
    if end:
        query = query.filter(models.Trace.started_at <= end)
    if env:
        query = query.filter(models.Trace.env == env)
    rows = query.order_by(func.count(models.Trace.id).desc()).limit(10).all()
    return [{"agent_id": row[0], "count": row[1]} for row in rows]
