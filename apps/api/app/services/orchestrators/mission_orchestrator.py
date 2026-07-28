"""
Mission Orchestrator Service

ARCHITECTURE NOTE:
This service is the ONLY place that knows about mock vs. real orchestration.
All callers (API routes) interact with `run_mission_orchestration(mission_id)`.

Routing:
    MOCK_MODE=true  → _mock_execute()       Sequential mock pipeline (unchanged)
    MOCK_MODE=false → _langgraph_execute()  Real LangGraph workflow via GraphExecutor

To activate LangGraph:
    1. Set MOCK_MODE=false in apps/api/.env
    2. Nothing else changes — not the API, not the frontend, not the schema.
"""

import uuid
import time
import logging
from datetime import datetime, timedelta

from app.core.config import settings
from app.schemas.domain import (
    MissionState, MissionOverview, OrchestratorMetadata, AuditMetadata,
    RiskLevel, MissionStatus, DispatcherDecision, DecisionResponse,
    ExecutionContext,
)
from app.services.agents.registry import AgentRegistry

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public Interface  (unchanged — API routes call only these two functions)
# ---------------------------------------------------------------------------

async def run_mission_orchestration(mission_id: str) -> MissionState:
    """
    Entry point for mission orchestration.
    Routes to mock or real LangGraph based on MOCK_MODE setting.
    """
    if settings.mock_mode:
        return await _mock_execute(mission_id)
    else:
        return await _langgraph_execute(mission_id)


async def submit_dispatcher_decision(
    mission_id: str,
    decision: DispatcherDecision,
) -> DecisionResponse:
    """Process and store a dispatcher decision."""
    return DecisionResponse(
        mission_id=mission_id,
        decision=decision.decision,
        status="RECORDED",
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        timestamp=datetime.utcnow(),
    )


# ---------------------------------------------------------------------------
# Shared State Builder
# Factored out to eliminate duplication between mock and LangGraph paths.
# ---------------------------------------------------------------------------

def _build_initial_state(mission_id: str) -> MissionState:
    """
    Constructs the initial MissionState scaffold shared by both execution paths.
    Populates mission context and audit metadata with mock data (real DB in Module 07).
    """
    now = datetime.utcnow()
    execution_id = uuid.uuid4().hex

    execution_context = ExecutionContext(
        execution_id=execution_id,
        correlation_id=f"corr-{execution_id[:8]}",
        workflow_version=settings.workflow_version,
        start_time=now,
    )

    return MissionState(
        mission_id=mission_id,
        execution_context=execution_context,
        mission=MissionOverview(
            mission_id=mission_id,
            flight_number="BA117",
            origin="LHR",
            destination="JFK",
            aircraft_model="A350-1000",
            tail_number="G-XWBA",
            departure_time=now + timedelta(hours=2),
            assigned_dispatcher="J. Davies",
            status=MissionStatus.PENDING_REVIEW,
            contrail_risk=RiskLevel.HIGH,
            priority="High",
        ),
        audit=AuditMetadata(
            mission_id=mission_id,
            created_at=now,
            last_updated=now,
            decisions=[],
        ),
    )


# ---------------------------------------------------------------------------
# Mock Orchestration  (MOCK_MODE=true — unchanged behaviour)
# ---------------------------------------------------------------------------

async def _mock_execute(mission_id: str) -> MissionState:
    """
    Executes a sequential mock pipeline of strongly-typed agents.
    Each agent populates a specific part of the MissionState context.
    """
    start = time.time()
    state = _build_initial_state(mission_id)

    pipeline = AgentRegistry.get_mission_pipeline()

    for agent in pipeline:
        try:
            state = await agent.execute(state)
        except Exception as e:
            from app.services.agents.base import ErrorStrategy
            if agent.error_strategy == ErrorStrategy.STOP_WORKFLOW:
                logger.error(
                    "Agent failed. Stopping workflow.",
                    extra={"agent": agent.name, "mission_id": state.mission_id},
                    exc_info=True,
                )
                raise
            else:
                logger.warning(
                    "Agent failed. Strategy: %s. Continuing.",
                    agent.error_strategy,
                    extra={"agent": agent.name, "mission_id": state.mission_id},
                )

    state.orchestrator = OrchestratorMetadata(
        workflow_version=settings.workflow_version,
        execution_id=uuid.uuid4().hex,
        total_execution_time_ms=int((time.time() - start) * 1000),
        completed_at=datetime.utcnow(),
        state="COMPLETED",
        mock_mode=True,
    )

    return state


# ---------------------------------------------------------------------------
# LangGraph Orchestration  (MOCK_MODE=false)
# ---------------------------------------------------------------------------

async def _langgraph_execute(mission_id: str) -> MissionState:
    """
    Executes the mission workflow via LangGraph StateGraph + GraphExecutor.

    Responsibilities delegated:
        - Graph topology      → app.services.graph.builder
        - Node functions      → app.services.graph.nodes
        - Execution metadata  → app.services.graph.executor.GraphExecutor
        - Timing telemetry    → app.services.graph.execution_metadata

    This function owns only: state initialisation and GraphExecutor wiring.
    """
    from app.services.graph.builder import get_graph
    from app.services.graph.executor import GraphExecutor

    initial_state = _build_initial_state(mission_id)

    executor = GraphExecutor(
        graph=get_graph(),
        workflow_version=settings.workflow_version,
    )

    return await executor.execute(initial_state)
