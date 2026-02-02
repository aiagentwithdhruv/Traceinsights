import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from sqlalchemy import select, func, desc, and_, case
from sqlalchemy.orm import Session

from . import models


def create_thread_if_missing(db: Session, thread_id: Optional[uuid.UUID]) -> Optional[uuid.UUID]:
    if not thread_id:
        return None
    thread = db.get(models.Thread, thread_id)
    if thread:
        return thread_id
    new_thread = models.Thread(id=thread_id)
    db.add(new_thread)
    db.flush()
    return thread_id


def create_trace(
    db: Session,
    trace_id: uuid.UUID,
    payload: Dict[str, Any],
    raw_trace_json: Dict[str, Any],
) -> models.Trace:
    trace = models.Trace(
        id=trace_id,
        thread_id=payload.get("thread_id"),
        user_id_hash=payload.get("user_id_hash"),
        agent_id=payload["agent_id"],
        env=payload["env"],
        started_at=payload.get("started_at"),
        ended_at=payload.get("ended_at"),
        total_latency_ms=payload.get("total_latency_ms"),
        total_tokens=payload.get("total_tokens"),
        total_cost_usd=payload.get("total_cost_usd"),
        status=payload.get("status"),
        error_type=payload.get("error_type"),
        raw_trace_json=raw_trace_json,
    )
    db.add(trace)
    return trace


def create_runs(db: Session, trace_id: uuid.UUID, runs: List[Dict[str, Any]]) -> None:
    for run in runs:
        run_id = run.get("id") or uuid.uuid4()
        db.add(
            models.Run(
                id=run_id,
                trace_id=trace_id,
                parent_run_id=run.get("parent_run_id"),
                type=run.get("type", "other"),
                name=run.get("name", "unknown"),
                started_at=run.get("started_at"),
                ended_at=run.get("ended_at"),
                latency_ms=run.get("latency_ms"),
                input_redacted=run.get("input"),
                output_redacted=run.get("output"),
                attributes=run.get("attributes"),
            )
        )


def upsert_trace_feature(
    db: Session,
    trace_id: uuid.UUID,
    summary: Optional[str] = None,
    embedding: Optional[List[float]] = None,
    frustration_score: Optional[float] = None,
    safety_flags: Optional[Dict[str, Any]] = None,
    top_tools: Optional[List[str]] = None,
    retrieval_count: Optional[int] = None,
    tool_error_count: Optional[int] = None,
) -> None:
    existing = db.get(models.TraceFeature, trace_id)
    if existing:
        if summary is not None:
            existing.summary = summary
        if embedding is not None:
            existing.embedding = embedding
        if frustration_score is not None:
            existing.frustration_score = frustration_score
        if safety_flags is not None:
            existing.safety_flags = safety_flags
        if top_tools is not None:
            existing.top_tools = top_tools
        if retrieval_count is not None:
            existing.retrieval_count = retrieval_count
        if tool_error_count is not None:
            existing.tool_error_count = tool_error_count
    else:
        db.add(
            models.TraceFeature(
                trace_id=trace_id,
                summary=summary,
                embedding=embedding,
                frustration_score=frustration_score,
                safety_flags=safety_flags,
                top_tools=top_tools,
                retrieval_count=retrieval_count,
                tool_error_count=tool_error_count,
            )
        )


def list_traces(
    db: Session,
    start: Optional[datetime],
    end: Optional[datetime],
    agent_id: Optional[str],
    env: Optional[str],
    status: Optional[str],
    error_type: Optional[str],
    thread_id: Optional[uuid.UUID],
    search: Optional[str],
) -> List[Dict[str, Any]]:
    query = select(models.Trace, models.TraceFeature).join(
        models.TraceFeature, models.TraceFeature.trace_id == models.Trace.id, isouter=True
    )
    filters = []
    if start:
        filters.append(models.Trace.started_at >= start)
    if end:
        filters.append(models.Trace.started_at <= end)
    if agent_id:
        filters.append(models.Trace.agent_id == agent_id)
    if env:
        filters.append(models.Trace.env == env)
    if status:
        filters.append(models.Trace.status == status)
    if error_type:
        filters.append(models.Trace.error_type == error_type)
    if thread_id:
        filters.append(models.Trace.thread_id == thread_id)
    if search:
        filters.append(models.TraceFeature.summary.ilike(f"%{search}%"))
    if filters:
        query = query.where(and_(*filters))
    query = query.order_by(desc(models.Trace.started_at)).limit(200)
    results = db.execute(query).all()
    response = []
    for trace, feature in results:
        response.append(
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
    return response


def get_trace_detail(db: Session, trace_id: uuid.UUID) -> Dict[str, Any]:
    trace = db.get(models.Trace, trace_id)
    if not trace:
        return {}
    runs = db.execute(select(models.Run).where(models.Run.trace_id == trace_id)).scalars().all()
    feature = db.get(models.TraceFeature, trace_id)
    return {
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
        "raw_trace_json": trace.raw_trace_json,
        "runs": [
            {
                "id": run.id,
                "trace_id": run.trace_id,
                "parent_run_id": run.parent_run_id,
                "type": run.type,
                "name": run.name,
                "started_at": run.started_at,
                "ended_at": run.ended_at,
                "latency_ms": run.latency_ms,
                "input": run.input_redacted,
                "output": run.output_redacted,
                "attributes": run.attributes,
            }
            for run in runs
        ],
        "features": {
            "summary": feature.summary if feature else None,
            "frustration_score": feature.frustration_score if feature else None,
            "safety_flags": feature.safety_flags if feature else None,
            "top_tools": feature.top_tools if feature else None,
            "retrieval_count": feature.retrieval_count if feature else None,
            "tool_error_count": feature.tool_error_count if feature else None,
        },
    }


def latest_cluster_timestamp(db: Session) -> Optional[datetime]:
    result = db.execute(select(models.Cluster.created_at).order_by(desc(models.Cluster.created_at)).limit(1)).scalar_one_or_none()
    return result


def latest_cluster_ids(db: Session) -> List[uuid.UUID]:
    latest = latest_cluster_timestamp(db)
    if not latest:
        return []
    results = db.execute(select(models.Cluster.id).where(models.Cluster.created_at == latest)).scalars().all()
    return list(results)


def fetch_cluster_aggregates(
    db: Session,
    cluster_id: uuid.UUID,
    window_days: int,
    env: Optional[str] = None,
) -> Dict[str, Any]:
    window_start = datetime.utcnow() - timedelta(days=window_days)
    total_query = select(func.count(models.Trace.id)).where(models.Trace.started_at >= window_start)
    if env:
        total_query = total_query.where(models.Trace.env == env)
    total = db.execute(total_query).scalar()
    total = total or 1
    base_query = (
        select(
            models.ClusterMember.cluster_id,
            func.count(models.ClusterMember.trace_id),
            func.avg(models.Trace.total_latency_ms),
            func.avg(models.Trace.total_cost_usd),
            func.avg(case((models.Trace.status == "success", 1), else_=0)),
        )
        .join(models.Trace, models.Trace.id == models.ClusterMember.trace_id)
        .where(models.ClusterMember.cluster_id == cluster_id)
        .group_by(models.ClusterMember.cluster_id)
    )
    if env:
        base_query = base_query.where(models.Trace.env == env)
    rows = db.execute(base_query).all()
    if not rows:
        return {
            "cluster_id": cluster_id,
            "percent_of_total": 0,
            "avg_latency": 0,
            "avg_cost": 0,
            "success_rate": 0,
        }
    row = rows[0]
    return {
        "cluster_id": row[0],
        "percent_of_total": float(row[1]) / total,
        "avg_latency": float(row[2] or 0),
        "avg_cost": float(row[3] or 0),
        "success_rate": float(row[4] or 0),
    }
