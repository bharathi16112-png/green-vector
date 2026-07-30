"""
Governance Service — Module 06

Returns a mission governance summary combining MissionState context
with persisted decision history.

Flow:
    Router
      → get_governance_summary()
      → mission_provider.get_state()    [current MissionState]
      → DecisionRepository              [persisted decisions]
      → governance_mapper               [pure projection]
      → MissionGovernanceSummary DTO

Module 06.5: Raises HTTPException 404 when mission not found, 503 when DB unavailable.
"""

import logging

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.database.session import SessionLocal
from app.repositories.decision_repository import DecisionRepository
from app.schemas.responses.governance import MissionGovernanceSummary
from app.services.mission_provider import mission_provider
from .governance_mapper import map_state_and_records_to_governance_summary

logger = logging.getLogger(__name__)


async def get_governance_summary(mission_id: str) -> MissionGovernanceSummary:
    """
    Returns a high-level governance summary for a mission.

    Combines:
    - MissionState (via MissionProvider — consistent with all other services)
    - DispatcherDecisionRecord list (via DecisionRepository — persistent source)

    MissionProvider is used here so the service never bypasses the gateway
    contract established in ADR-008.

    Raises:
        HTTPException 404: Mission does not exist.
        HTTPException 503: Database connection unavailable.
    """
    # Flight context from MissionProvider (consistent with timeline, decision services)
    try:
        state = await mission_provider.get_state(mission_id)
    except HTTPException:
        raise
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_governance_summary: database unavailable while fetching state",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc
    except Exception as exc:
        logger.warning(
            "get_governance_summary: mission not found",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=404,
            detail=f"Mission {mission_id} not found",
        ) from exc

    # Decision history from repository (source of truth for governance)
    try:
        async with SessionLocal() as session:
            repo = DecisionRepository(session)
            records = await repo.get_decisions_for_mission(mission_id)
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_governance_summary: database unavailable while fetching decisions",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc

    logger.info(
        "Governance summary retrieved",
        extra={
            "mission_id": mission_id,
            "decisions": len(records),
            "is_dispatched": records[-1].decision == "APPROVE" if records else False,
        },
    )
    return map_state_and_records_to_governance_summary(state, records)
