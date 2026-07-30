"""
Recommendation Version Service — Module 06

Returns the history of AI recommendation versions reviewed for a mission.
Each dispatcher decision captures the recommendation_version at the time
of review, producing a traceable recommendation audit trail.

Flow:  Router → get_recommendation_versions() → DecisionRepository → mapper → DTO

Module 06.5: Raises HTTPException 503 when database is unavailable.
"""

import logging

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.database.session import SessionLocal
from app.repositories.decision_repository import DecisionRepository
from app.schemas.responses.governance import RecommendationVersionsResponse
from .governance_mapper import map_records_to_recommendation_versions

logger = logging.getLogger(__name__)


async def get_recommendation_versions(mission_id: str) -> RecommendationVersionsResponse:
    """
    Returns each version of the AI recommendation reviewed by a dispatcher.

    In the current implementation, recommendation_version is "v3" for all
    Module 06 decisions. In Module 07, when recommendations are regenerated
    with real data, the version will increment and this service will surface
    the full review history.

    Raises:
        HTTPException 503: Database connection unavailable.
    """
    try:
        async with SessionLocal() as session:
            repo = DecisionRepository(session)
            records = await repo.get_decisions_for_mission(mission_id)
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_recommendation_versions: database unavailable",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc

    logger.info(
        "Recommendation versions retrieved",
        extra={"mission_id": mission_id, "versions": len(records)},
    )
    return map_records_to_recommendation_versions(mission_id, records)
