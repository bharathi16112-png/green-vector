"""
Mission Orchestrator Service

ARCHITECTURE NOTE:
This service is the ONLY place that knows about mock vs. real orchestration.
All callers (API routes) interact with `run_mission_orchestration(mission_id)`.

In Module 05, to activate LangGraph:
    1. Set MOCK_MODE=false in environment
    2. Implement `_langgraph_execute(mission_id)` below
    3. Nothing else changes — not the API, not the frontend.
"""

import uuid
import time
from datetime import datetime, timedelta
from app.core.config import settings
from app.schemas.domain import (
    MissionState, MissionOverview, OrchestratorMetadata, AuditMetadata,
    RiskLevel, MissionStatus, DispatcherDecision, DecisionResponse
)
from app.services.agents.weather_agent import WeatherAgent
from app.services.agents.contrail_agent import ContrailAgent
from app.services.agents.fuel_agent import FuelAgent
from app.services.agents.safety_agent import SafetyAgent
from app.services.agents.explainability_agent import ExplainabilityAgent


# ---------------------------------------------------------------------------
# Public Interface
# ---------------------------------------------------------------------------

async def run_mission_orchestration(mission_id: str) -> MissionState:
    """
    Entry point for mission orchestration.
    Routes to mock or real LangGraph based on MOCK_MODE.
    """
    if settings.mock_mode:
        return await _mock_execute(mission_id)
    else:
        return await _langgraph_execute(mission_id)  # Module 06


async def submit_dispatcher_decision(
    mission_id: str,
    decision: DispatcherDecision
) -> DecisionResponse:
    """Process and store a dispatcher decision."""
    return DecisionResponse(
        mission_id=mission_id,
        decision=decision.decision,
        status="RECORDED",
        audit_id=f"AUD-{uuid.uuid4().hex[:8].upper()}",
        timestamp=datetime.utcnow()
    )


# ---------------------------------------------------------------------------
# Mock Orchestration (Module 05)
# ---------------------------------------------------------------------------

async def _mock_execute(mission_id: str) -> MissionState:
    """
    Executes a sequential mock pipeline of strongly-typed agents.
    Each agent populates a specific part of the MissionState context and API contract.
    """
    start = time.time()
    now = datetime.utcnow()

    # Base state initialized before agents
    state = MissionState(
        mission_id=mission_id,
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
            decisions=[]
        )
    )

    pipeline = [
        WeatherAgent(),
        ContrailAgent(),
        FuelAgent(),
        SafetyAgent(),
        ExplainabilityAgent()
    ]

    for agent in pipeline:
        state = await agent.execute(state)

    state.orchestrator = OrchestratorMetadata(
        workflow_version="1.1.0-agentic",
        execution_id=uuid.uuid4().hex,
        total_execution_time_ms=int((time.time() - start) * 1000),
        completed_at=datetime.utcnow(),
        state="COMPLETED"
    )

    return state


# ---------------------------------------------------------------------------
# Future LangGraph Orchestration (Module 06)
# ---------------------------------------------------------------------------

async def _langgraph_execute(mission_id: str) -> MissionState:
    """
    Future integration point for LangGraph workflow execution.
    """
    raise NotImplementedError("LangGraph orchestration will be implemented in Module 06")
