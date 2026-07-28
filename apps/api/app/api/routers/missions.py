from fastapi import APIRouter
from typing import List
from datetime import datetime, timedelta
from app.schemas.domain import (
    Mission, Flight, Aircraft, ContrailAnalysis, RiskLevel, MissionStatus,
    MissionState, DispatcherDecision, DecisionResponse, ScenariosResponse
)
from app.services.orchestrators.mission_orchestrator import submit_dispatcher_decision
from app.services.mission_provider import mission_provider
from app.services.scenario_service import get_scenarios
from app.schemas.responses.timeline import ExecutionTimelineResponse
from app.services.timeline.timeline_service import get_mission_timeline
from app.schemas.responses.replay import ReplayMissionResponse
from app.services.replay.replay_service import get_mission_replay
from app.schemas.responses.decision import DecisionSummaryResponse
from app.services.decision.decision_service import get_decision_summary
# Module 06 — Governance endpoints
from app.schemas.responses.governance import (
    DecisionHistoryResponse,
    AuditHistoryResponse,
    MissionGovernanceSummary,
    RecommendationVersionsResponse,
)
from app.services.governance import (
    get_decision_history,
    get_audit_history,
    get_governance_summary,
    get_recommendation_versions,
)

router = APIRouter(prefix="/api/v1/missions", tags=["missions"])


# ---------------------------------------------------------------------------
# Missions List (Operations Center)
# ---------------------------------------------------------------------------

def generate_mock_missions() -> List[Mission]:
    now = datetime.utcnow()
    return [
        Mission(id="m-001", status=MissionStatus.PENDING_REVIEW, priority="High",
                flight=Flight(id="f-001", flight_number="BA117", origin="LHR", destination="JFK",
                              departure_time=now + timedelta(hours=2), arrival_time=now + timedelta(hours=9)),
                aircraft=Aircraft(id="a-001", tail_number="G-XWBA", model="A350-1000"),
                weatherSummary="Clear at LHR, strong headwinds over Atlantic.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.HIGH, impact_score=85.0),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=5)),
        Mission(id="m-002", status=MissionStatus.IN_PROGRESS, priority="Medium",
                flight=Flight(id="f-002", flight_number="BA213", origin="LHR", destination="BOS",
                              departure_time=now + timedelta(hours=3), arrival_time=now + timedelta(hours=10)),
                aircraft=Aircraft(id="a-002", tail_number="G-ZBJB", model="B787-8"),
                weatherSummary="Slight turbulence expected.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.MEDIUM, impact_score=45.0),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=15)),
        Mission(id="m-003", status=MissionStatus.DISPATCHED, priority="Low",
                flight=Flight(id="f-003", flight_number="BA1482", origin="LHR", destination="EDI",
                              departure_time=now + timedelta(hours=1), arrival_time=now + timedelta(hours=2)),
                aircraft=Aircraft(id="a-003", tail_number="G-EUUX", model="A320"),
                weatherSummary="Clear skies.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.LOW, impact_score=10.0),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=30)),
        Mission(id="m-004", status=MissionStatus.ANALYZING, priority="High",
                flight=Flight(id="f-004", flight_number="BA5", origin="LHR", destination="NRT",
                              departure_time=now + timedelta(hours=5), arrival_time=now + timedelta(hours=19)),
                aircraft=Aircraft(id="a-004", tail_number="G-STBA", model="B777-300ER"),
                weatherSummary="Typhoon warning near NRT.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.UNKNOWN, impact_score=0.0),
                analysisStatus="IN_PROGRESS", lastUpdated=now - timedelta(minutes=2)),
        Mission(id="m-005", status=MissionStatus.PENDING_REVIEW, priority="Critical",
                flight=Flight(id="f-005", flight_number="BA269", origin="LHR", destination="LAX",
                              departure_time=now + timedelta(hours=2), arrival_time=now + timedelta(hours=12)),
                aircraft=Aircraft(id="a-005", tail_number="G-XWBB", model="A350-1000"),
                weatherSummary="Severe storms over US Midwest, reroute likely.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.HIGH, impact_score=92.5),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=1)),
        Mission(id="m-006", status=MissionStatus.DRAFT, priority="Medium",
                flight=Flight(id="f-006", flight_number="BA295", origin="LHR", destination="ORD",
                              departure_time=now + timedelta(hours=6), arrival_time=now + timedelta(hours=14)),
                aircraft=Aircraft(id="a-006", tail_number="G-ZBJC", model="B787-8"),
                weatherSummary="Standard conditions.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.LOW, impact_score=15.0),
                analysisStatus="PENDING", lastUpdated=now - timedelta(minutes=60)),
        Mission(id="m-007", status=MissionStatus.PENDING_REVIEW, priority="Medium",
                flight=Flight(id="f-007", flight_number="BA11", origin="LHR", destination="SIN",
                              departure_time=now + timedelta(hours=4), arrival_time=now + timedelta(hours=17)),
                aircraft=Aircraft(id="a-007", tail_number="G-STBB", model="B777-300ER"),
                weatherSummary="Clear route.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.HIGH, impact_score=75.0),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=10)),
        Mission(id="m-008", status=MissionStatus.DISPATCHED, priority="Low",
                flight=Flight(id="f-008", flight_number="BA902", origin="LHR", destination="FRA",
                              departure_time=now + timedelta(hours=1), arrival_time=now + timedelta(hours=2)),
                aircraft=Aircraft(id="a-008", tail_number="G-EUUY", model="A320"),
                weatherSummary="Light rain at FRA.",
                contrail_analysis=ContrailAnalysis(risk_level=RiskLevel.LOW, impact_score=5.0),
                analysisStatus="COMPLETED", lastUpdated=now - timedelta(minutes=45)),
    ]


@router.get("", response_model=List[Mission])
async def get_missions():
    return generate_mock_missions()


# ---------------------------------------------------------------------------
# Mission Detail (Mission Workspace)
# ---------------------------------------------------------------------------

@router.get("/{mission_id}", response_model=MissionState)
async def get_mission(mission_id: str):
    """
    Returns the full MissionState for a given mission.
    This is the primary entry point for the Mission Workspace.
    All sub-endpoints (decision-summary, timeline, replay) share the same
    MissionState via MissionProvider without re-running orchestration.
    """
    return await mission_provider.get_state(mission_id)


@router.post("/{mission_id}/decision", response_model=DecisionResponse)
async def submit_decision(mission_id: str, decision: DispatcherDecision):
    """
    Records a dispatcher decision for a mission.
    The DispatcherDecision model forms the permanent audit trail record.
    """
    return await submit_dispatcher_decision(mission_id, decision)


@router.get("/{mission_id}/scenarios", response_model=ScenariosResponse)
async def get_mission_scenarios(mission_id: str):
    """
    Returns three route scenarios with ISSR geometry, metrics, and narrative.
    In Module 06, this will invoke the LangGraph Scenario Generator node.
    """
    return await get_scenarios(mission_id)

@router.get("/{mission_id}/timeline", response_model=ExecutionTimelineResponse)
async def get_mission_timeline_endpoint(mission_id: str):
    """
    Returns the execution timeline representing the AI workflow steps.
    """
    return await get_mission_timeline(mission_id)

@router.get("/{mission_id}/replay", response_model=ReplayMissionResponse)
async def get_mission_replay_endpoint(mission_id: str):
    """
    Returns the replay frames for a completed mission workflow.
    """
    return await get_mission_replay(mission_id)

@router.get("/{mission_id}/decision-summary", response_model=DecisionSummaryResponse)
async def get_mission_decision_summary(mission_id: str):
    """
    Returns the Decision Center payload for a mission.
    Includes recommendation, trade-offs, evidence, and operational impact.
    """
    return await get_decision_summary(mission_id)


# ---------------------------------------------------------------------------
# Governance Endpoints — Module 06
# New endpoints. No existing frontend contracts change.
# ---------------------------------------------------------------------------

@router.get("/{mission_id}/decisions", response_model=DecisionHistoryResponse)
async def get_mission_decisions(mission_id: str):
    """
    Returns the full chronological decision history for a mission.
    Sourced directly from the persistent decision store — not from MissionState cache.
    """
    return await get_decision_history(mission_id)


@router.get("/{mission_id}/audit", response_model=AuditHistoryResponse)
async def get_mission_audit(mission_id: str):
    """
    Returns the sequenced audit event log for a mission.
    Suitable for compliance review and post-incident analysis.
    """
    return await get_audit_history(mission_id)


@router.get("/{mission_id}/governance", response_model=MissionGovernanceSummary)
async def get_mission_governance(mission_id: str):
    """
    Returns a high-level governance summary for a mission.
    Combines MissionState flight context with persisted decision history.
    """
    return await get_governance_summary(mission_id)


@router.get("/{mission_id}/recommendation-versions", response_model=RecommendationVersionsResponse)
async def get_mission_recommendation_versions(mission_id: str):
    """
    Returns all recommendation versions reviewed by dispatchers for this mission.
    Enables tracking of how AI recommendations evolved across decision cycles.
    """
    return await get_recommendation_versions(mission_id)
