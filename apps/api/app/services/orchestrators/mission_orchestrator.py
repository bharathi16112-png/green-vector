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
from datetime import datetime, timedelta
from app.schemas.domain import (
    MissionState, MissionOverview, AIRecommendation, RecommendationOption,
    TradeOffMetrics, Explainability, ExplainabilityEvidence, OperationalImpact,
    AgentStatus, AgentStatusEnum, OrchestratorMetadata, AuditMetadata,
    RiskLevel, MissionStatus, DecisionEnum,
    DispatcherDecision, DecisionResponse
)

# Toggle this via environment config in production
MOCK_MODE = True


# ---------------------------------------------------------------------------
# Public Interface
# ---------------------------------------------------------------------------

async def run_mission_orchestration(mission_id: str) -> MissionState:
    """
    Entry point for mission orchestration.
    Routes to mock or real LangGraph based on MOCK_MODE.
    """
    if MOCK_MODE:
        return _mock_execute(mission_id)
    else:
        return await _langgraph_execute(mission_id)  # Module 05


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
        timestamp=datetime.utcnow(),
        mock_mode=MOCK_MODE,
    )


# ---------------------------------------------------------------------------
# Mock Orchestration (Module 03)
# ---------------------------------------------------------------------------

def _mock_execute(mission_id: str) -> MissionState:
    """
    Simulates sequential LangGraph node execution with deterministic mock data.
    Each section maps 1:1 to a future LangGraph node output.
    """
    now = datetime.utcnow()
    t = now - timedelta(minutes=3)  # Simulated execution start

    # Simulate agent execution times
    agents = [
        AgentStatus(
            agent_name="Weather Intelligence",
            status=AgentStatusEnum.COMPLETED,
            started_at=t,
            finished_at=t + timedelta(milliseconds=312),
            duration_ms=312,
            confidence=0.96,
            summary="Clear conditions at LHR. Persistent ISSR layer at FL390–FL410 over North Atlantic. "
                    "Headwinds averaging 65 kts.",
        ),
        AgentStatus(
            agent_name="Contrail Intelligence",
            status=AgentStatusEnum.COMPLETED,
            started_at=t + timedelta(milliseconds=312),
            finished_at=t + timedelta(milliseconds=890),
            duration_ms=578,
            confidence=0.92,
            summary="High contrail formation probability between 50°N–55°N at FL390. "
                    "Avoidance corridor identified at FL370.",
        ),
        AgentStatus(
            agent_name="Fuel Trade-off",
            status=AgentStatusEnum.COMPLETED,
            started_at=t + timedelta(milliseconds=890),
            finished_at=t + timedelta(milliseconds=1340),
            duration_ms=450,
            confidence=0.89,
            summary="Altitude reduction to FL370 results in +1.8% fuel burn. "
                    "Net CO₂e avoided: 2,340 kg. Climate benefit ratio: 4.2x.",
        ),
        AgentStatus(
            agent_name="Safety Validation",
            status=AgentStatusEnum.COMPLETED,
            started_at=t + timedelta(milliseconds=1340),
            finished_at=t + timedelta(milliseconds=1620),
            duration_ms=280,
            confidence=0.99,
            summary="No airspace conflicts at FL370. RVSM compliant. "
                    "No NOTAM restrictions on proposed track.",
        ),
        AgentStatus(
            agent_name="Explainability Generation",
            status=AgentStatusEnum.COMPLETED,
            started_at=t + timedelta(milliseconds=1620),
            finished_at=t + timedelta(milliseconds=1920),
            duration_ms=300,
            confidence=0.95,
            summary="Evidence synthesised from 4 sources. "
                    "Recommendation confidence: 0.91.",
        ),
    ]

    mission = MissionOverview(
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
    )

    recommendation = AIRecommendation(
        recommended_option="Alternative A",
        reasoning_summary=(
            "A persistent ISSR layer at FL390 creates a high-confidence contrail corridor "
            "across the North Atlantic. Reducing cruise altitude to FL370 avoids this layer "
            "with a minimal fuel penalty of 1.8%, while achieving an estimated 2,340 kg CO₂e "
            "climate-forcing reduction — a 4.2x climate benefit ratio."
        ),
        confidence=0.91,
        uncertainty="Low uncertainty. Weather forecast accuracy 96%. ISSR prediction confidence 92%.",
        generated_at=t + timedelta(milliseconds=1920),
        options=[
            RecommendationOption(
                label="Current Plan",
                action="Cruise at FL390 as filed.",
                altitude_ft=39000,
                fuel_delta_pct=0.0,
                co2e_reduction_kg=0.0,
                contrail_risk=RiskLevel.HIGH,
                confidence=0.0,
                notes="High contrail formation probability. Not recommended.",
            ),
            RecommendationOption(
                label="Alternative A",
                action="Reduce cruise altitude to FL370 between 50°N–55°N.",
                altitude_ft=37000,
                fuel_delta_pct=+1.8,
                co2e_reduction_kg=2340.0,
                contrail_risk=RiskLevel.LOW,
                confidence=0.91,
                notes="Optimal balance of climate benefit and fuel cost.",
            ),
            RecommendationOption(
                label="Alternative B",
                action="Lateral reroute 80nm south of standard track.",
                altitude_ft=39000,
                fuel_delta_pct=+3.2,
                co2e_reduction_kg=2100.0,
                contrail_risk=RiskLevel.MEDIUM,
                confidence=0.74,
                notes="Higher fuel cost. Moderate contrail avoidance.",
            ),
        ],
    )

    tradeoff = TradeOffMetrics(
        current_altitude_ft=39000,
        recommended_altitude_ft=37000,
        current_fuel_kg=62800.0,
        recommended_fuel_kg=63930.0,
        fuel_delta_pct=+1.8,
        current_contrail_risk=RiskLevel.HIGH,
        recommended_contrail_risk=RiskLevel.LOW,
        current_climate_impact="High (persistent contrail formation likely)",
        recommended_climate_impact="Low (below ISSR layer)",
        current_flight_time_min=442,
        recommended_flight_time_min=444,
    )

    explainability = Explainability(
        summary=(
            "The recommendation is driven by a high-confidence ISSR detection at FL390 "
            "and a favourable climate benefit ratio of 4.2x at FL370."
        ),
        evidence=[
            ExplainabilityEvidence(
                source="Weather Forecast",
                finding="ECMWF model shows RHi > 100% at FL390 along 55% of the planned route.",
                confidence=0.96,
                impact="HIGH",
            ),
            ExplainabilityEvidence(
                source="ISSR Prediction",
                finding="Persistent supersaturation layer confirmed between FL388–FL412 over NATL.",
                confidence=0.92,
                impact="HIGH",
            ),
            ExplainabilityEvidence(
                source="Route Optimizer",
                finding="FL370 avoidance corridor available. No airspace conflict. 2-min delay only.",
                confidence=0.89,
                impact="MEDIUM",
            ),
            ExplainabilityEvidence(
                source="Fuel Model",
                finding="Fuel penalty at FL370: +1.8% (1,130 kg). Climate benefit ratio: 4.2x.",
                confidence=0.89,
                impact="MEDIUM",
            ),
        ],
    )

    impact = OperationalImpact(
        fuel_increase_kg=1130.0,
        co2e_reduction_kg=2340.0,
        schedule_impact_min=2,
        passenger_impact="None. Arrival within schedule tolerance.",
        safety_assessment="No impact. Airspace validated.",
    )

    orchestrator = OrchestratorMetadata(
        workflow_version="1.0",
        execution_id=f"GV-{uuid.uuid4().hex[:6].upper()}",
        total_execution_time_ms=1920,
        completed_at=t + timedelta(milliseconds=1920),
        state="COMPLETED",
        mock_mode=True,
    )

    audit = AuditMetadata(
        mission_id=mission_id,
        created_at=now - timedelta(minutes=10),
        last_updated=now - timedelta(minutes=3),
        decisions=[],
    )

    return MissionState(
        mission=mission,
        recommendation=recommendation,
        tradeoff=tradeoff,
        impact=impact,
        explainability=explainability,
        agents=agents,
        orchestrator=orchestrator,
        audit=audit,
        mock_mode=MOCK_MODE,
    )


# ---------------------------------------------------------------------------
# Future LangGraph Orchestration (Module 05 — stub only)
# ---------------------------------------------------------------------------

async def _langgraph_execute(mission_id: str) -> MissionState:
    """
    STUB — Implement in Module 05.
    Replace with: return await langgraph_workflow.ainvoke({"mission_id": mission_id})
    """
    raise NotImplementedError("LangGraph orchestration is not yet implemented.")
