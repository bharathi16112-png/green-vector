from app.schemas.responses.timeline import ExecutionTimelineResponse, TimelineSummary
from app.services.orchestrators.mission_orchestrator import run_mission_orchestration
from app.schemas.domain import AgentStatusEnum
from .timeline_mapper import map_state_to_timeline

async def get_mission_timeline(mission_id: str) -> ExecutionTimelineResponse:
    """
    Temporary implementation:
    TimelineService invokes Mission Orchestrator because persistence is not yet introduced.

    Future implementation:
    TimelineService will consume persisted MissionState from a database without re-running the AI workflow.
    """
    
    # 1. Fetch State
    state = await run_mission_orchestration(mission_id)
    
    # 2. Map Events
    events = map_state_to_timeline(state)
    
    # 3. Compute Summary
    total_agents = len(state.agents)
    successful_agents = sum(1 for a in state.agents if a.status == AgentStatusEnum.COMPLETED)
    failed_agents = sum(1 for a in state.agents if a.status == AgentStatusEnum.FAILED)
    llm_calls = sum(1 for a in state.agents if a.llm_metadata is not None)
    
    # Execution time is either explicitly calculated or sum of duration
    exec_time = state.orchestrator.total_duration_ms
    if exec_time is None and state.orchestrator.started_at and state.orchestrator.completed_at:
        exec_time = int((state.orchestrator.completed_at - state.orchestrator.started_at).total_seconds() * 1000)
    elif exec_time is None:
        exec_time = sum((a.duration_ms or 0) for a in state.agents)

    summary = TimelineSummary(
        workflow_version=state.orchestrator.workflow_version,
        execution_time_ms=exec_time,
        total_agents=total_agents,
        successful_agents=successful_agents,
        failed_agents=failed_agents,
        llm_calls=llm_calls,
        dispatcher_decision=state.decision.action if state.decision else None
    )
    
    # 4. Construct Response
    return ExecutionTimelineResponse(
        mission_id=mission_id,
        execution_id=state.orchestrator.execution_id,
        summary=summary,
        events=events
    )
