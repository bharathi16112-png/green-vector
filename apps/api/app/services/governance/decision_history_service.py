"""
Decision History Service — Module 06

Returns the full decision history for a mission from the database.

Flow:  Router → get_decision_history() → DecisionRepository → governance_mapper → DTO
"""

import logging

from app.database.session import SessionLocal
from app.repositories.decision_repository import DecisionRepository
from app.schemas.responses.governance import DecisionHistoryResponse
from .governance_mapper import map_records_to_decision_history

logger = logging.getLogger(__name__)


async def get_decision_history(mission_id: str) -> DecisionHistoryResponse:
    """
    Returns all persisted decisions for a mission in chronological order.

    Does NOT go through MissionProvider — this reads directly from the
    DecisionRepository because the decision history is its own concern,
    independent of the current MissionState computation.
    """
    async with SessionLocal() as session:
        repo = DecisionRepository(session)
        records = await repo.get_decisions_for_mission(mission_id)

    logger.info(
        "Decision history retrieved",
        extra={"mission_id": mission_id, "count": len(records)},
    )
    return map_records_to_decision_history(mission_id, records)
