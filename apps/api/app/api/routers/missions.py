from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.dependencies.auth import require_authenticated, require_dispatcher
from typing import List, Optional
from app.schemas.domain import (
    Mission,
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
# Module 07 — Real mission data
from app.repositories.mission_repository import MissionRepository
from app.services.missions import mission_mapper

router = APIRouter(prefix="/api/v1/missions", tags=["missions"])


# ---------------------------------------------------------------------------
# Missions List (Operations Center)
# ---------------------------------------------------------------------------

@router.get("", response_model=List[Mission], dependencies=[Depends(require_authenticated)])
async def get_missions(
    status: Optional[str] = None,
    assigned_dispatcher: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    repo = MissionRepository(db)
    records = await repo.list_missions(status=status, assigned_dispatcher=assigned_dispatcher)
    return [mission_mapper.mission_record_to_mission(r) for r in records]


# ---------------------------------------------------------------------------
# Mission Detail (Mission Workspace)
# ---------------------------------------------------------------------------

@router.get("/{mission_id}", response_model=MissionState, dependencies=[Depends(require_authenticated)])
async def get_mission(mission_id: str):
    """
    Returns the full MissionState for a given mission.
    This is the primary entry point for the Mission Workspace.
    All sub-endpoints (decision-summary, timeline, replay) share the same
    MissionState via MissionProvider without re-running orchestration.
    """
    return await mission_provider.get_state(mission_id)


@router.post("/{mission_id}/decision", response_model=DecisionResponse, dependencies=[Depends(require_dispatcher)])
async def submit_decision(mission_id: str, decision: DispatcherDecision):
    """
    Records a dispatcher decision for a mission.
    The DispatcherDecision model forms the permanent audit trail record.
    """
    return await submit_dispatcher_decision(mission_id, decision)


@router.get("/{mission_id}/scenarios", response_model=ScenariosResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_scenarios(mission_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns three route scenarios with ISSR geometry, metrics, and narrative.
    Passes actual mission context (origin, destination, contrail risk) so
    scenarios reflect the real route rather than a generic placeholder.
    In Module 06, this will invoke the LangGraph Scenario Generator node.
    """
    repo = MissionRepository(db)
    record = await repo.get_mission(mission_id)
    if record is not None:
        return await get_scenarios(
            mission_id,
            origin=record.origin,
            destination=record.destination,
            contrail_risk=record.contrail_risk,
            contrail_impact_score=record.contrail_impact_score,
            flight_number=record.flight_number,
        )
    # Fallback: mission not in DB yet (e.g. in-memory mock mode)
    return await get_scenarios(mission_id)

@router.get("/{mission_id}/timeline", response_model=ExecutionTimelineResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_timeline_endpoint(mission_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns the execution timeline representing the AI workflow steps.
    """
    return await get_mission_timeline(mission_id, db)

@router.get("/{mission_id}/replay", response_model=ReplayMissionResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_replay_endpoint(mission_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns the replay frames for a completed mission workflow.
    """
    return await get_mission_replay(mission_id, db)

@router.get("/{mission_id}/decision-summary", response_model=DecisionSummaryResponse, dependencies=[Depends(require_authenticated)])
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

@router.get("/{mission_id}/decisions", response_model=DecisionHistoryResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_decisions(mission_id: str):
    """
    Returns the full chronological decision history for a mission.
    Sourced directly from the persistent decision store — not from MissionState cache.
    """
    return await get_decision_history(mission_id)


@router.get("/{mission_id}/audit", response_model=AuditHistoryResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_audit(mission_id: str):
    """
    Returns the sequenced audit event log for a mission.
    Suitable for compliance review and post-incident analysis.
    """
    return await get_audit_history(mission_id)


@router.get("/{mission_id}/governance", response_model=MissionGovernanceSummary, dependencies=[Depends(require_authenticated)])
async def get_mission_governance(mission_id: str):
    """
    Returns a high-level governance summary for a mission.
    Combines MissionState flight context with persisted decision history.
    """
    return await get_governance_summary(mission_id)


@router.get("/{mission_id}/recommendation-versions", response_model=RecommendationVersionsResponse, dependencies=[Depends(require_authenticated)])
async def get_mission_recommendation_versions(mission_id: str):
    """
    Returns all recommendation versions reviewed by dispatchers for this mission.
    Enables tracking of how AI recommendations evolved across decision cycles.
    """
    return await get_recommendation_versions(mission_id)
