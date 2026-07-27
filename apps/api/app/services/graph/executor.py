"""
Graph Executor

The GraphExecutor is the single execution layer between the Mission Orchestrator
and LangGraph. It owns:

    - Execution ID generation (prefixed, professional format)
    - Graph loading via the singleton get_graph()
    - Graph invocation with MemorySaver thread context
    - GraphExecutionMetadata collection from node timing records
    - AgentStatus backfill (started_at / finished_at) from NodeExecutionRecords
    - OrchestratorMetadata population on the result MissionState
    - Failure handling — captures partial metadata on graph halt

Architecture:

    Mission Orchestrator
            │
            ▼
      GraphExecutor          ← this class
            │
            ▼
        LangGraph

Reusability:
    Future graphs (Scenario Generator, Mission Replay, Analytics) can each
    instantiate their own GraphExecutor with a different compiled graph,
    reusing all execution, timing, and error-handling logic.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from app.core.config import settings
from app.schemas.domain import (
    AgentStatusEnum,
    MissionState,
    OrchestratorMetadata,
)
from app.services.graph.execution_metadata import (
    GraphExecutionMetadata,
    NodeExecutionRecord,
)

if TYPE_CHECKING:
    from langgraph.graph.graph import CompiledGraph


class GraphExecutor:
    """
    Generic, reusable graph execution layer.

    Parameters
    ----------
    graph:
        A compiled LangGraph StateGraph ready for ainvoke().
    workflow_version:
        Semantic version string surfaced in OrchestratorMetadata and logs.
        Should come from settings.workflow_version (Rec 5).
    """

    def __init__(self, graph: "CompiledGraph", workflow_version: str) -> None:
        self._graph = graph
        self._workflow_version = workflow_version

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def execute(self, initial_state: MissionState) -> MissionState:
        """
        Execute the compiled graph and return a fully annotated MissionState.

        On success:
            - All 5 agents have run and populated their sections of MissionState
            - AgentStatus entries have started_at / finished_at set
            - OrchestratorMetadata reflects COMPLETED status

        On failure:
            - Completed nodes remain in state.agents with their timing
            - OrchestratorMetadata reflects FAILED status and total elapsed time
            - The exception is re-raised for the orchestrator to handle
        """
        execution_id = self._generate_execution_id()
        graph_started_at = datetime.utcnow()

        config = {
            "configurable": {
                "thread_id": execution_id,  # MemorySaver replay key
            }
        }

        try:
            raw_result = await self._graph.ainvoke(
                initial_state, config=config
            )
            graph_completed_at = datetime.utcnow()

            # LangGraph returns a dict when StateGraph is typed with a Pydantic model.
            # Reconstruct the strongly-typed MissionState from it.
            if isinstance(raw_result, dict):
                result_state = MissionState(**raw_result)
            else:
                result_state = raw_result  # type: ignore[assignment]

            metadata = self._build_metadata(
                execution_id=execution_id,
                graph_status="COMPLETED",
                result_state=result_state,
                started_at=graph_started_at,
                completed_at=graph_completed_at,
            )
            result_state.orchestrator = self._build_orchestrator_metadata(
                metadata, mock_mode=False
            )
            return result_state

        except Exception as exc:
            graph_completed_at = datetime.utcnow()

            # Build partial metadata from whatever nodes completed before halt
            metadata = self._build_metadata(
                execution_id=execution_id,
                graph_status="FAILED",
                result_state=initial_state,
                started_at=graph_started_at,
                completed_at=graph_completed_at,
                error=str(exc),
            )
            initial_state.orchestrator = self._build_orchestrator_metadata(
                metadata, mock_mode=False
            )
            raise

    # ------------------------------------------------------------------
    # Execution ID (Rec 6)
    # ------------------------------------------------------------------

    def _generate_execution_id(self) -> str:
        """
        Returns a prefixed, human-readable execution ID.
        Format: {settings.execution_id_prefix}-{7-char uppercase hex}
        Example: GV-MSN-7C2FD91
        """
        prefix = settings.execution_id_prefix
        suffix = uuid.uuid4().hex[:7].upper()
        return f"{prefix}-{suffix}"

    # ------------------------------------------------------------------
    # Metadata construction
    # ------------------------------------------------------------------

    def _build_metadata(
        self,
        execution_id: str,
        graph_status: str,
        result_state: MissionState,
        started_at: datetime,
        completed_at: datetime,
        error: str | None = None,
    ) -> GraphExecutionMetadata:
        """
        Derives GraphExecutionMetadata from AgentStatus entries on the state.

        AgentStatus.started_at / finished_at are the single source of truth
        because they were set by node functions immediately before/after
        agent execution (Rec 11).
        """
        node_records: list[NodeExecutionRecord] = []

        for agent_status in result_state.agents:
            record_started = agent_status.started_at or started_at
            record_finished = agent_status.finished_at or completed_at
            record_duration = agent_status.duration_ms or int(
                (record_finished - record_started).total_seconds() * 1000
            )
            node_records.append(
                NodeExecutionRecord(
                    node_name=agent_status.agent_name,
                    started_at=record_started,
                    finished_at=record_finished,
                    duration_ms=record_duration,
                    status=(
                        "COMPLETED"
                        if agent_status.status == AgentStatusEnum.COMPLETED
                        else "FAILED"
                    ),
                    error=agent_status.summary
                    if agent_status.status == AgentStatusEnum.FAILED
                    else None,
                    llm_metadata=agent_status.llm_metadata,
                )
            )

        total_ms = int((completed_at - started_at).total_seconds() * 1000)

        return GraphExecutionMetadata(
            execution_id=execution_id,
            workflow_version=self._workflow_version,
            graph_status=graph_status,  # type: ignore[arg-type]
            node_records=node_records,
            total_duration_ms=total_ms,
            started_at=started_at,
            completed_at=completed_at,
        )

    def _build_orchestrator_metadata(
        self,
        metadata: GraphExecutionMetadata,
        mock_mode: bool,
    ) -> OrchestratorMetadata:
        """Maps GraphExecutionMetadata → OrchestratorMetadata (the public contract field)."""
        return OrchestratorMetadata(
            workflow_version=metadata.workflow_version,
            execution_id=metadata.execution_id,
            total_execution_time_ms=metadata.total_duration_ms,
            completed_at=metadata.completed_at,
            state=metadata.graph_status,
            mock_mode=mock_mode,
        )
