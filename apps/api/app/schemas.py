from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional, List, Dict

from pydantic import BaseModel, Field


class IngestRun(BaseModel):
    id: Optional[uuid.UUID] = None
    parent_run_id: Optional[uuid.UUID] = None
    type: str = "other"
    name: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    latency_ms: Optional[float] = None
    input: Optional[Dict[str, Any]] = None
    output: Optional[Dict[str, Any]] = None
    attributes: Optional[Dict[str, Any]] = None
    children: Optional[List["IngestRun"]] = None


class IngestPayload(BaseModel):
    thread_id: Optional[uuid.UUID] = None
    trace_id: Optional[uuid.UUID] = None
    agent_id: str
    env: str
    user_id_hash: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    total_latency_ms: Optional[float] = None
    total_tokens: Optional[int] = None
    total_cost_usd: Optional[float] = None
    status: Optional[str] = None
    error_type: Optional[str] = None
    runs: List[IngestRun]
    raw_trace_json: Optional[Dict[str, Any]] = None


class TraceSummary(BaseModel):
    id: uuid.UUID
    thread_id: Optional[uuid.UUID] = None
    agent_id: str
    env: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    total_latency_ms: Optional[float] = None
    total_tokens: Optional[int] = None
    total_cost_usd: Optional[float] = None
    status: Optional[str] = None
    error_type: Optional[str] = None
    summary: Optional[str] = None
    frustration_score: Optional[float] = None


class TraceDetail(BaseModel):
    id: uuid.UUID
    thread_id: Optional[uuid.UUID]
    agent_id: str
    env: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    total_latency_ms: Optional[float]
    total_tokens: Optional[int]
    total_cost_usd: Optional[float]
    status: Optional[str]
    error_type: Optional[str]
    raw_trace_json: Dict[str, Any]
    runs: List[Dict[str, Any]]
    features: Dict[str, Any]


class ClusterAggregate(BaseModel):
    cluster_id: uuid.UUID
    title: str
    description: Optional[str]
    percent_of_total: float
    success_rate: float
    avg_latency: float
    avg_cost: float
    top_tools: List[str]
    top_error_types: List[str]


class ClusterLatestResponse(BaseModel):
    clusters: List[ClusterAggregate]
    total_traces: int
    window_days: int


class ClusterDetail(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    recommended_actions: List[str]
    examples: List[Dict[str, Any]]
    members: List[TraceSummary]
