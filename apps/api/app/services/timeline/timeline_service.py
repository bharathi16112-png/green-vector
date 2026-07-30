import logging
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.schemas.responses.timeline import ExecutionTimelineResponse, TimelineSummary
from app.services.mission_provider import mission_provider
from app.schemas.domain import AgentStatusEnum
from app.repositories.decision_repository import DecisionRepository
from .timeline_mapper import map_state_to_timeline


logger = logging.getLogger(__name__)


async def get_mission_timeline(mission_id: str, db: AsyncSession) -> ExecutionTimelineResponse:
    """
    Returns the execution timeline for a completed mission workflow.

    Consumes MissionState from the shared MissionProvider — never re-executes
    the orchestration workflow independently.

    Module 06.5: Raises HTTPException 404 when mission not found,
    503 when database is unavailable.
    Populates TimelineSummary.dispatcher_decision from DecisionRepository.
    """
    # 1. Fetch State (from cache, not from a new orchestration run)
    try:
        state = await mission_provider.get_state(mission_id)
    except HTTPException:
        raise
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_mission_timeline: database unavailable",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc
    except Exception as exc:
        logger.warning(
            "get_mission_timeline: mission not found",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=404,
            detail=f"Mission {mission_id} not found",
        ) from exc

    # 2. Retrieve latest dispatcher decision from repository (defensive — never fails timeline)
    decision_repo = DecisionRepository(db)
    try:
        latest_decision = await decision_repo.get_latest_decision(mission_id)
        dispatcher_decision: Optional[str] = latest_decision.decision if latest_decision else None
    except Exception as exc:
        logger.error(
            "get_mission_timeline: failed to retrieve latest decision",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        dispatcher_decision = None

    # 3. Map Events
    events = map_state_to_timeline(state)

    # 4. Compute Summary
    total_agents = len(state.agents)
    successful_agents = sum(1 for a in state.agents if a.status == AgentStatusEnum.COMPLETED)
    failed_agents = sum(1 for a in state.agents if a.status == AgentStatusEnum.FAILED)
    llm_calls = sum(1 for a in state.agents if a.llm_metadata is not None)

    # Execution time is either explicitly calculated or sum of durations
    exec_time = state.orchestrator.total_execution_time_ms if state.orchestrator else None
    if exec_time is None:
        exec_time = sum((a.duration_ms or 0) for a in state.agents)

    summary = TimelineSummary(
        workflow_version=state.orchestrator.workflow_version if state.orchestrator else settings.workflow_version,
        execution_time_ms=exec_time,
        total_agents=total_agents,
        successful_agents=successful_agents,
        failed_agents=failed_agents,
        llm_calls=llm_calls,
        dispatcher_decision=dispatcher_decision,
    )

    # 5. Construct Response
    return ExecutionTimelineResponse(
        mission_id=mission_id,
        execution_id=state.orchestrator.execution_id if state.orchestrator else mission_id,
        summary=summary,
        events=events,
    )
