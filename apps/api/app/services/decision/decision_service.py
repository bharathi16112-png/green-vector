import logging

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.schemas.responses.decision import DecisionSummaryResponse
from app.services.mission_provider import mission_provider
from .decision_mapper import map_mission_to_decision_summary

logger = logging.getLogger(__name__)


async def get_decision_summary(mission_id: str) -> DecisionSummaryResponse:
    """
    Returns the Decision Center summary for a mission.

    Consumes MissionState from the shared MissionProvider — never re-executes
    the orchestration workflow independently.

    Module 06.5: Raises HTTPException 404 when mission not found,
    503 when database is unavailable.
    """
    try:
        state = await mission_provider.get_state(mission_id)
    except HTTPException:
        raise
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_decision_summary: database unavailable",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc
    except Exception as exc:
        logger.warning(
            "get_decision_summary: mission not found",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=404,
            detail=f"Mission {mission_id} not found",
        ) from exc
    return map_mission_to_decision_summary(state)
