import logging

from app.schemas.responses.decision import DecisionSummaryResponse
from app.services.mission_provider import mission_provider
from .decision_mapper import map_mission_to_decision_summary

logger = logging.getLogger(__name__)


async def get_decision_summary(mission_id: str) -> DecisionSummaryResponse:
    """
    Returns the Decision Center summary for a mission.

    Consumes MissionState from the shared MissionProvider — never re-executes
    the orchestration workflow independently.

    Module 06: MissionProvider will read from persisted DB state. No change
    to this function's signature or behaviour.
    """
    state = await mission_provider.get_state(mission_id)
    return map_mission_to_decision_summary(state)
