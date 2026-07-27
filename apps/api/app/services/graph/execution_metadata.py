"""
Graph Execution Metadata

Internal timing and telemetry models for LangGraph node execution.
These are NOT part of the public API contract — they feed OrchestratorMetadata
and backfill AgentStatus.started_at / finished_at as the single source of truth.

Designed to be Gemini-ready: retry_count, token_usage, and llm_latency_ms are
defined now (zero/null today) so Milestone 3 integration adds no schema migration.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class NodeExecutionRecord(BaseModel):
    """
    Timing and telemetry record for a single LangGraph node execution.

    Single source of truth for per-node timing.
    AgentStatus.started_at / finished_at are derived from this record
    by GraphExecutor after graph completion.
    """
    node_name: str
    started_at: datetime
    finished_at: datetime
    duration_ms: int
    status: Literal["COMPLETED", "FAILED"]
    error: Optional[str] = None

    # Gemini-ready fields — populated in Milestone 3 (LLM integration)
    retry_count: int = 0
    token_usage: Optional[int] = None       # Total tokens consumed by node
    llm_latency_ms: Optional[int] = None    # LLM round-trip latency in milliseconds


class GraphExecutionMetadata(BaseModel):
    """
    Aggregate execution metadata for a complete graph run.

    Collected by GraphExecutor after graph.ainvoke() completes.
    Drives OrchestratorMetadata population and Agent Timeline UI.
    """
    execution_id: str
    workflow_version: str
    graph_status: Literal["COMPLETED", "FAILED", "PARTIAL"]
    node_records: list[NodeExecutionRecord]
    total_duration_ms: int
    started_at: datetime
    completed_at: datetime

    @property
    def completed_node_count(self) -> int:
        return sum(1 for r in self.node_records if r.status == "COMPLETED")

    @property
    def failed_node_count(self) -> int:
        return sum(1 for r in self.node_records if r.status == "FAILED")
