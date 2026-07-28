import logging

from app.core.config import settings
from app.schemas.responses.timeline import ExecutionTimelineResponse, TimelineSummary
from app.services.mission_provider import mission_provider
from app.schemas.domain import AgentStatusEnum
from .timeline_mapper import map_state_to_timeline


logger = logging.getLogger(__name__)


async def get_mission_timeline(mission_id: str) -> ExecutionTimelineResponse:
    """
    Returns the execution timeline for a completed mission workflow.

    Consumes MissionState from the shared MissionProvider — never re-executes
    the orchestration workflow independently.

    Module 06: MissionProvider will read from persisted DB state. No change
    to this function's signature or behaviour.
    """
    # 1. Fetch State (from cache, not from a new orchestration run)
    state = await mission_provider.get_state(mission_id)

    # 2. Map Events
    events = map_state_to_timeline(state)

    # 3. Compute Summary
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
        dispatcher_decision=None,  # Populated in Module 06 from persisted decisions
    )

    # 4. Construct Response
    return ExecutionTimelineResponse(
        mission_id=mission_id,
        execution_id=state.orchestrator.execution_id if state.orchestrator else mission_id,
        summary=summary,
        events=events,
    )
