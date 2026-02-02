import json
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any

import numpy as np
from sqlalchemy import select

from app.db import SessionLocal
from app import models, crud
from app.ai import embedding_client, llm_client
from app.trace_processing import build_trace_narrative
from .celery_app import celery_app


def _get_trace_runs(db, trace_id: uuid.UUID) -> List[Dict[str, Any]]:
    runs = db.execute(select(models.Run).where(models.Run.trace_id == trace_id)).scalars().all()
    return [
        {
            "id": run.id,
            "type": run.type,
            "name": run.name,
            "input": run.input_redacted,
            "output": run.output_redacted,
            "attributes": run.attributes,
        }
        for run in runs
    ]


@celery_app.task(name="worker.tasks.summarize_and_embed_trace")
def summarize_and_embed_trace(trace_id: str) -> str:
    trace_uuid = uuid.UUID(trace_id)
    db = SessionLocal()
    try:
        feature = db.get(models.TraceFeature, trace_uuid)
        if feature and feature.summary and feature.embedding is not None:
            return "already_summarized"
        runs = _get_trace_runs(db, trace_uuid)
        summary, tool_names = build_trace_narrative(runs)
        embeddings = embedding_client.embed([summary])
        crud.upsert_trace_feature(
            db,
            trace_uuid,
            summary=summary,
            embedding=embeddings[0],
            top_tools=tool_names[:5],
        )
        db.commit()
        return "ok"
    finally:
        db.close()


@celery_app.task(name="worker.tasks.compute_attributes")
def compute_attributes(trace_id: str) -> str:
    trace_uuid = uuid.UUID(trace_id)
    db = SessionLocal()
    try:
        trace = db.get(models.Trace, trace_uuid)
        feature = db.get(models.TraceFeature, trace_uuid)
        if feature and feature.frustration_score is not None:
            return "already_computed"
        runs = _get_trace_runs(db, trace_uuid)
        user_messages = []
        for run in runs:
            if run["type"] == "llm":
                input_msg = run.get("input") or {}
                if isinstance(input_msg, dict) and input_msg.get("content"):
                    user_messages.append(str(input_msg.get("content"))[:500])
        prompt = "Rate user frustration from 0 to 1.\n\n" + "\n".join(user_messages[:5])
        frustration = llm_client.judge_frustration(prompt) if user_messages else 0.2
        retrieval_count = len([r for r in runs if r["type"] == "retrieval"])
        tool_error_count = len([r for r in runs if r["type"] == "tool" and r.get("output", {}).get("error")])
        if trace:
            if not trace.error_type and tool_error_count > 0:
                trace.error_type = "tool"
            if not trace.status:
                trace.status = "fail" if tool_error_count > 0 else "success"
        crud.upsert_trace_feature(
            db,
            trace_uuid,
            frustration_score=frustration,
            retrieval_count=retrieval_count,
            tool_error_count=tool_error_count,
        )
        db.commit()
        return "ok"
    finally:
        db.close()


@celery_app.task(name="worker.tasks.cluster_traces")
def cluster_traces(window_days: int = 7) -> str:
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(minutes=10)
        recent_clusters = (
            db.query(models.Cluster)
            .filter(models.Cluster.created_at >= cutoff)
            .filter(models.Cluster.model_version == f"v1-{window_days}d")
            .all()
        )
        if recent_clusters:
            recent_ids = [c.id for c in recent_clusters]
            db.query(models.ClusterMember).filter(models.ClusterMember.cluster_id.in_(recent_ids)).delete(synchronize_session=False)
            db.query(models.ClusterLabel).filter(models.ClusterLabel.cluster_id.in_(recent_ids)).delete(synchronize_session=False)
            db.query(models.Cluster).filter(models.Cluster.id.in_(recent_ids)).delete(synchronize_session=False)
            db.commit()
        window_start = datetime.utcnow() - timedelta(days=window_days)
        rows = (
            db.query(models.TraceFeature, models.Trace)
            .join(models.Trace, models.Trace.id == models.TraceFeature.trace_id)
            .filter(models.Trace.started_at >= window_start)
            .filter(models.TraceFeature.embedding.isnot(None))
            .all()
        )
        if not rows:
            return "no_data"
        trace_ids = [row[1].id for row in rows]
        embeddings = np.array([row[0].embedding for row in rows])
        labels, algo_name, params = _cluster_embeddings(embeddings)
        created_at = datetime.utcnow()
        clusters = {}
        for idx, label in enumerate(labels):
            if label == -1:
                continue
            if label not in clusters:
                cluster = models.Cluster(
                    id=uuid.uuid4(),
                    model_version=f"v1-{window_days}d",
                    created_at=created_at,
                    algo=algo_name,
                    params=params,
                )
                db.add(cluster)
                clusters[label] = cluster
        db.flush()
        for idx, label in enumerate(labels):
            if label == -1:
                continue
            cluster = clusters[label]
            db.add(
                models.ClusterMember(
                    cluster_id=cluster.id,
                    trace_id=trace_ids[idx],
                    score=None,
                )
            )
        db.commit()
        for cluster in clusters.values():
            label_clusters.delay(str(cluster.id))
        return "ok"
    finally:
        db.close()


def _cluster_embeddings(embeddings: np.ndarray):
    algo_name = "hdbscan"
    params = {"min_cluster_size": 5}
    try:
        import umap
        import hdbscan

        reducer = umap.UMAP(n_neighbors=15, n_components=5, metric="cosine")
        reduced = reducer.fit_transform(embeddings)
        clusterer = hdbscan.HDBSCAN(min_cluster_size=5)
        labels = clusterer.fit_predict(reduced)
        if len(set(labels)) <= 1:
            raise ValueError("HDBSCAN produced no clusters")
        return labels, algo_name, params
    except Exception:
        from sklearn.cluster import KMeans

        algo_name = "kmeans"
        k = min(8, max(2, int(len(embeddings) ** 0.5)))
        params = {"k": k}
        kmeans = KMeans(n_clusters=k, random_state=42)
        labels = kmeans.fit_predict(embeddings)
        return labels, algo_name, params


@celery_app.task(name="worker.tasks.label_clusters")
def label_clusters(cluster_id: str) -> str:
    db = SessionLocal()
    try:
        cluster_uuid = uuid.UUID(cluster_id)
        existing = db.get(models.ClusterLabel, cluster_uuid)
        if existing:
            return "already_labeled"
        members = (
            db.query(models.TraceFeature, models.Trace)
            .join(models.ClusterMember, models.ClusterMember.trace_id == models.TraceFeature.trace_id)
            .join(models.Trace, models.Trace.id == models.TraceFeature.trace_id)
            .filter(models.ClusterMember.cluster_id == cluster_uuid)
            .limit(20)
            .all()
        )
        summaries = [row[0].summary for row in members if row[0].summary]
        prompt = _build_label_prompt(summaries)
        response = llm_client.label_cluster(prompt)
        label_data = _parse_label_response(response.get("text", ""))
        examples = [
            {"trace_id": str(row[1].id), "rationale": row[0].summary or ""} for row in members[:5]
        ]
        db.add(
            models.ClusterLabel(
                cluster_id=cluster_uuid,
                title=label_data["title"],
                description=label_data["description"],
                top_keywords=label_data["keywords"],
                recommended_actions=label_data["recommended_actions"],
                examples=examples,
            )
        )
        db.commit()
        return "ok"
    finally:
        db.close()


def _build_label_prompt(summaries: List[str]) -> str:
    return (
        "You are labeling a cluster of traces. Return ONLY valid JSON (no markdown). "
        "Schema: {title: string, description: string, keywords: string[], "
        "recommended_actions: string[]}. Summaries:\n"
        + "\n".join(f"- {summary}" for summary in summaries[:20])
    )


def _parse_label_response(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    if "```" in cleaned:
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
    if "{" in cleaned and "}" in cleaned:
        cleaned = cleaned[cleaned.find("{") : cleaned.rfind("}") + 1]
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = {
            "title": "Mixed cluster",
            "description": cleaned[:200],
            "keywords": [],
            "recommended_actions": [],
        }
    return {
        "title": data.get("title") or "Cluster",
        "description": data.get("description") or "",
        "keywords": data.get("keywords") or [],
        "recommended_actions": data.get("recommended_actions") or [],
    }
