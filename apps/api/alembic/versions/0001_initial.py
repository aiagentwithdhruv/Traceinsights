"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-02-03 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "threads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_table(
        "traces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("thread_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("threads.id"), nullable=True),
        sa.Column("user_id_hash", sa.Text(), nullable=True),
        sa.Column("agent_id", sa.Text(), nullable=False),
        sa.Column("env", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_latency_ms", sa.Float(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("total_cost_usd", sa.Float(), nullable=True),
        sa.Column("status", sa.Enum("success", "partial", "fail", name="trace_status"), nullable=True),
        sa.Column("error_type", sa.Enum("tool", "llm", "retrieval", "timeout", "unknown", name="error_type"), nullable=True),
        sa.Column("raw_trace_json", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_traces_started_at", "traces", ["started_at"])
    op.create_index("ix_traces_agent_id", "traces", ["agent_id"])
    op.create_index("ix_traces_env", "traces", ["env"])
    op.create_index("ix_traces_status", "traces", ["status"])
    op.create_index("ix_traces_error_type", "traces", ["error_type"])
    op.create_index("ix_traces_thread_id", "traces", ["thread_id"])

    op.create_table(
        "runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("trace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("traces.id"), nullable=False),
        sa.Column("parent_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=True),
        sa.Column("type", sa.Enum("llm", "tool", "retrieval", "chain", "other", name="run_type"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latency_ms", sa.Float(), nullable=True),
        sa.Column("input_redacted", postgresql.JSONB(), nullable=True),
        sa.Column("output_redacted", postgresql.JSONB(), nullable=True),
        sa.Column("attributes", postgresql.JSONB(), nullable=True),
    )

    op.create_table(
        "trace_features",
        sa.Column("trace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("traces.id"), primary_key=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("embedding", Vector(1536), nullable=True),
        sa.Column("frustration_score", sa.Float(), nullable=True),
        sa.Column("safety_flags", postgresql.JSONB(), nullable=True),
        sa.Column("top_tools", postgresql.JSONB(), nullable=True),
        sa.Column("retrieval_count", sa.Integer(), nullable=True),
        sa.Column("tool_error_count", sa.Integer(), nullable=True),
    )

    op.create_table(
        "clusters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("algo", sa.Text(), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=True),
    )

    op.create_table(
        "cluster_members",
        sa.Column("cluster_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("clusters.id"), primary_key=True),
        sa.Column("trace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("traces.id"), primary_key=True),
        sa.Column("score", sa.Float(), nullable=True),
    )

    op.create_table(
        "cluster_labels",
        sa.Column("cluster_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("clusters.id"), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("top_keywords", postgresql.JSONB(), nullable=True),
        sa.Column("recommended_actions", postgresql.JSONB(), nullable=True),
        sa.Column("examples", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("cluster_labels")
    op.drop_table("cluster_members")
    op.drop_table("clusters")
    op.drop_table("trace_features")
    op.drop_table("runs")
    op.drop_index("ix_traces_thread_id", table_name="traces")
    op.drop_index("ix_traces_error_type", table_name="traces")
    op.drop_index("ix_traces_status", table_name="traces")
    op.drop_index("ix_traces_env", table_name="traces")
    op.drop_index("ix_traces_agent_id", table_name="traces")
    op.drop_index("ix_traces_started_at", table_name="traces")
    op.drop_table("traces")
    op.drop_table("threads")
