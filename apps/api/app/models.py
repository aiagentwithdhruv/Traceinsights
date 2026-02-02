import uuid
from sqlalchemy import (
    Column,
    String,
    DateTime,
    Float,
    Integer,
    Enum,
    ForeignKey,
    JSON,
    Index,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector

from .db import Base


TraceStatus = Enum("success", "partial", "fail", name="trace_status")
ErrorType = Enum("tool", "llm", "retrieval", "timeout", "unknown", name="error_type")
RunType = Enum("llm", "tool", "retrieval", "chain", "other", name="run_type")


class Thread(Base):
    __tablename__ = "threads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Trace(Base):
    __tablename__ = "traces"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id = Column(UUID(as_uuid=True), ForeignKey("threads.id"), nullable=True)
    user_id_hash = Column(Text, nullable=True)
    agent_id = Column(Text, nullable=False)
    env = Column(Text, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    total_latency_ms = Column(Float, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    total_cost_usd = Column(Float, nullable=True)
    status = Column(TraceStatus, nullable=True)
    error_type = Column(ErrorType, nullable=True)
    raw_trace_json = Column(JSONB, nullable=False)


class Run(Base):
    __tablename__ = "runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trace_id = Column(UUID(as_uuid=True), ForeignKey("traces.id"), nullable=False)
    parent_run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=True)
    type = Column(RunType, nullable=False, default="other")
    name = Column(Text, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    latency_ms = Column(Float, nullable=True)
    input_redacted = Column(JSONB, nullable=True)
    output_redacted = Column(JSONB, nullable=True)
    attributes = Column(JSONB, nullable=True)


class TraceFeature(Base):
    __tablename__ = "trace_features"

    trace_id = Column(UUID(as_uuid=True), ForeignKey("traces.id"), primary_key=True)
    summary = Column(Text, nullable=True)
    embedding = Column(Vector(1536), nullable=True)
    frustration_score = Column(Float, nullable=True)
    safety_flags = Column(JSONB, nullable=True)
    top_tools = Column(JSONB, nullable=True)
    retrieval_count = Column(Integer, nullable=True)
    tool_error_count = Column(Integer, nullable=True)


class Cluster(Base):
    __tablename__ = "clusters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    algo = Column(Text, nullable=False)
    params = Column(JSONB, nullable=True)


class ClusterMember(Base):
    __tablename__ = "cluster_members"

    cluster_id = Column(UUID(as_uuid=True), ForeignKey("clusters.id"), primary_key=True)
    trace_id = Column(UUID(as_uuid=True), ForeignKey("traces.id"), primary_key=True)
    score = Column(Float, nullable=True)


class ClusterLabel(Base):
    __tablename__ = "cluster_labels"

    cluster_id = Column(UUID(as_uuid=True), ForeignKey("clusters.id"), primary_key=True)
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    top_keywords = Column(JSONB, nullable=True)
    recommended_actions = Column(JSONB, nullable=True)
    examples = Column(JSONB, nullable=True)


Index("ix_traces_started_at", Trace.started_at)
Index("ix_traces_agent_id", Trace.agent_id)
Index("ix_traces_env", Trace.env)
Index("ix_traces_status", Trace.status)
Index("ix_traces_error_type", Trace.error_type)
Index("ix_traces_thread_id", Trace.thread_id)
