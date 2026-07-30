"""
Audit Service — Module 06

Returns a sequenced audit event log for a mission.

Flow:  Router → get_audit_history() → DecisionRepository → governance_mapper → DTO

Module 06.5: Raises HTTPException 503 when database is unavailable.
"""

import logging

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.database.session import SessionLocal
from app.repositories.decision_repository import DecisionRepository
from app.schemas.responses.governance import AuditHistoryResponse
from .governance_mapper import map_records_to_audit_history

logger = logging.getLogger(__name__)


async def get_audit_history(mission_id: str) -> AuditHistoryResponse:
    """
    Returns an ordered audit event log for a mission.

    Events are sequenced (1, 2, 3 ...) chronologically so the audit trail
    is self-describing without requiring timestamps to be compared.

    Raises:
        HTTPException 503: Database connection unavailable.
    """
    try:
        async with SessionLocal() as session:
            repo = DecisionRepository(session)
            records = await repo.get_decisions_for_mission(mission_id)
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "get_audit_history: database unavailable",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc

    logger.info(
        "Audit history retrieved",
        extra={"mission_id": mission_id, "events": len(records)},
    )
    return map_records_to_audit_history(mission_id, records)
