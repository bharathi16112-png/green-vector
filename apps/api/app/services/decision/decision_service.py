from app.schemas.responses.decision import DecisionSummaryResponse
from app.services.orchestrators.mission_orchestrator import run_mission_orchestration
from .decision_mapper import map_mission_to_decision_summary


async def get_decision_summary(mission_id: str) -> DecisionSummaryResponse:
    """
    Returns the Decision Center summary for a mission.

    Temporary implementation:
    Invokes Mission Orchestrator to obtain MissionState because persistence is not yet introduced.

    Future implementation (Module 06):
    Will consume persisted MissionState from a database without re-running the AI workflow.

    This service never invokes LangGraph beyond the existing orchestration path.
    """
    state = await run_mission_orchestration(mission_id)
    return map_mission_to_decision_summary(state)
