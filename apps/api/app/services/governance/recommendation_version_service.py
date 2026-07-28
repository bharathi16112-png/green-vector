"""
Recommendation Version Service — Module 06

Returns the history of AI recommendation versions reviewed for a mission.
Each dispatcher decision captures the recommendation_version at the time
of review, producing a traceable recommendation audit trail.

Flow:  Router → get_recommendation_versions() → DecisionRepository → mapper → DTO
"""

import logging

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
    """
    async with SessionLocal() as session:
        repo = DecisionRepository(session)
        records = await repo.get_decisions_for_mission(mission_id)

    logger.info(
        "Recommendation versions retrieved",
        extra={"mission_id": mission_id, "versions": len(records)},
    )
    return map_records_to_recommendation_versions(mission_id, records)
