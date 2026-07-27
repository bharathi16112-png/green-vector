"""
LangGraph Node Functions

One thin node function per agent. No business logic lives here.
All domain logic is owned by the agent implementations.

Node naming convention: {domain}_{function} using full operational terminology
so graph visualisations and logs are self-documenting.

AGENTS registry: module-level singletons — agents are instantiated once at import
time and reused across all graph invocations (Rec 1). No repeated object creation.

Error handling respects each agent's declared ErrorStrategy:
  - STOP_WORKFLOW     → node re-raises; LangGraph halts the graph.
  - GRACEFUL_DEGRADATION / PARTIAL_COMPLETION → node catches, records FAILED
    status, and returns state; LangGraph continues to the next node.
"""

from __future__ import annotations

from datetime import datetime

from app.schemas.domain import AgentStatus, AgentStatusEnum, MissionState
from app.services.agents.base import BaseAgent, ErrorStrategy
from app.services.agents.contrail_agent import ContrailAgent
from app.services.agents.explainability_agent import ExplainabilityAgent
from app.services.agents.fuel_agent import FuelAgent
from app.services.agents.safety_agent import SafetyAgent
from app.services.agents.weather_agent import WeatherAgent

# ---------------------------------------------------------------------------
# Singleton Agent Registry (Rec 1)
# Instantiated once at module load — zero allocation overhead per request.
# ---------------------------------------------------------------------------

AGENTS: dict[str, BaseAgent] = {
    "weather_intelligence":      WeatherAgent(),
    "contrail_analysis":         ContrailAgent(),
    "fuel_tradeoff":             FuelAgent(),
    "safety_validation":         SafetyAgent(),
    "explainability_generation": ExplainabilityAgent(),
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _backfill_timing(state: MissionState, started_at: datetime) -> None:
    """
    Patches started_at and finished_at on the most recently appended AgentStatus.

    The agent's execute() appends an AgentStatus but cannot know its own
    started_at from the node's perspective. This ensures the AgentStatus entry
    matches the NodeExecutionRecord — single source of truth (Rec 11).
    """
    if not state.agents:
        return
    finished_at = datetime.utcnow()
    last = state.agents[-1]
    state.agents[-1] = last.model_copy(update={
        "started_at": started_at,
        "finished_at": finished_at,
    })


def _record_failure(
    state: MissionState,
    agent_name: str,
    started_at: datetime,
    exc: Exception,
) -> None:
    """Appends a FAILED AgentStatus when an agent raises an exception."""
    finished_at = datetime.utcnow()
    duration_ms = int((finished_at - started_at).total_seconds() * 1000)
    state.agents.append(
        AgentStatus(
            agent_name=agent_name,
            status=AgentStatusEnum.FAILED,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            summary=f"Node failed: {type(exc).__name__}: {exc}",
        )
    )


# ---------------------------------------------------------------------------
# Node Functions (Rec 9 — descriptive names)
# ---------------------------------------------------------------------------

async def weather_intelligence_node(state: MissionState) -> MissionState:
    """
    Delegates to WeatherAgent singleton.
    ErrorStrategy: STOP_WORKFLOW — re-raises on failure.
    """
    started_at = datetime.utcnow()
    try:
        state = await AGENTS["weather_intelligence"].execute(state)
        _backfill_timing(state, started_at)
        return state
    except Exception as exc:
        _record_failure(state, "Weather Intelligence", started_at, exc)
        raise


async def contrail_analysis_node(state: MissionState) -> MissionState:
    """
    Delegates to ContrailAgent singleton.
    ErrorStrategy: GRACEFUL_DEGRADATION — catches failure, graph continues.
    """
    started_at = datetime.utcnow()
    try:
        state = await AGENTS["contrail_analysis"].execute(state)
        _backfill_timing(state, started_at)
        return state
    except Exception as exc:
        _record_failure(state, "Contrail Intelligence", started_at, exc)
        return state  # Graceful degradation — do not halt the graph


async def fuel_tradeoff_node(state: MissionState) -> MissionState:
    """
    Delegates to FuelAgent singleton.
    ErrorStrategy: STOP_WORKFLOW — re-raises on failure.
    """
    started_at = datetime.utcnow()
    try:
        state = await AGENTS["fuel_tradeoff"].execute(state)
        _backfill_timing(state, started_at)
        return state
    except Exception as exc:
        _record_failure(state, "Fuel Trade-off", started_at, exc)
        raise


async def safety_validation_node(state: MissionState) -> MissionState:
    """
    Delegates to SafetyAgent singleton.
    ErrorStrategy: STOP_WORKFLOW — re-raises on failure.
    """
    started_at = datetime.utcnow()
    try:
        state = await AGENTS["safety_validation"].execute(state)
        _backfill_timing(state, started_at)
        return state
    except Exception as exc:
        _record_failure(state, "Safety Validation", started_at, exc)
        raise


async def explainability_generation_node(state: MissionState) -> MissionState:
    """
    Delegates to ExplainabilityAgent singleton.
    ErrorStrategy: PARTIAL_COMPLETION — catches failure, graph continues to END.
    """
    started_at = datetime.utcnow()
    try:
        state = await AGENTS["explainability_generation"].execute(state)
        _backfill_timing(state, started_at)
        return state
    except Exception as exc:
        _record_failure(state, "Explainability Engine", started_at, exc)
        return state  # Partial completion — surface what we have
