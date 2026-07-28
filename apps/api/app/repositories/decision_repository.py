"""
DecisionRepository — Module 06

Owns all SQLAlchemy interactions for DispatcherDecisionRecord.
No SQL outside this class.

Responsibilities:
- Save an immutable dispatcher decision record (APPEND-ONLY)
- Retrieve decision history for a mission (ordered chronologically)
- Retrieve a single decision by audit_id
- Retrieve the latest decision for a mission (for timeline integration)

Immutability guarantee:
    There are NO update or delete methods on this repository.
    Every dispatcher decision is permanent once written.
    This aligns with ADR-005 (HITL Decision Model) — the audit trail must
    be authoritative and complete for regulatory compliance.
"""

import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DispatcherDecisionRecord

logger = logging.getLogger(__name__)


class DecisionRepository:
    """
    Async, append-only repository for DispatcherDecisionRecord.

    Injected with an AsyncSession per request.
    All reads are ordered by decided_at ascending (chronological history).
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Write (append-only)
    # ------------------------------------------------------------------

    async def save_decision(
        self, record: DispatcherDecisionRecord
    ) -> DispatcherDecisionRecord:
        """
        Persists an immutable dispatcher decision record.
        The caller constructs the record; this method adds it to the session
        and flushes to assign a primary key without committing.
        """
        self._session.add(record)
        await self._session.flush()

        logger.info(
            "DecisionRepository: decision persisted",
            extra={
                "audit_id": record.audit_id,
                "mission_id": record.mission_id,
                "decision": record.decision,
                "dispatcher": record.dispatcher,
                "execution_id": record.execution_id,
            },
        )
        return record

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_decisions_for_mission(
        self, mission_id: str
    ) -> list[DispatcherDecisionRecord]:
        """
        Returns all decisions for a mission in chronological order.
        Returns an empty list when no decisions exist.
        """
        stmt = (
            select(DispatcherDecisionRecord)
            .where(DispatcherDecisionRecord.mission_id == mission_id)
            .order_by(DispatcherDecisionRecord.decided_at.asc())
        )
        result = await self._session.execute(stmt)
        records = list(result.scalars().all())

        logger.debug(
            "DecisionRepository: decisions retrieved",
            extra={"mission_id": mission_id, "count": len(records)},
        )
        return records

    async def get_latest_decision(
        self, mission_id: str
    ) -> Optional[DispatcherDecisionRecord]:
        """
        Returns the most recent decision for a mission, or None.
        Used by the timeline service to surface the dispatcher action.
        """
        stmt = (
            select(DispatcherDecisionRecord)
            .where(DispatcherDecisionRecord.mission_id == mission_id)
            .order_by(DispatcherDecisionRecord.decided_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_audit_id(
        self, audit_id: str
    ) -> Optional[DispatcherDecisionRecord]:
        """
        Returns a decision by its unique audit ID, or None.
        Used by governance services to look up specific decisions.
        """
        stmt = select(DispatcherDecisionRecord).where(
            DispatcherDecisionRecord.audit_id == audit_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def count_decisions_for_mission(self, mission_id: str) -> int:
        """
        Returns the total number of decisions recorded for a mission.
        Used by governance summary services.
        """
        records = await self.get_decisions_for_mission(mission_id)
        return len(records)
