"""
MissionRepository — Module 06

Owns all SQLAlchemy interactions for MissionStateCacheRecord.
No SQL outside this class.

Responsibilities:
- Save a serialised MissionState to the database
- Retrieve the most recent MissionState for a given (mission_id, workflow_version, mock_mode)
- Delete (invalidate) a cached record so the next read triggers re-execution

Serialisation contract:
- Save:    MissionState.model_dump_json()  → Text column
- Restore: MissionState.model_validate_json(blob) ← Text column
  Pydantic owns the schema; this repository owns the storage boundary only.

Compound lookup key:
    (mission_id, workflow_version, mock_mode)
Mirrors the CachedMissionProvider key so DatabaseMissionProvider can swap in
without changing any caller behaviour (ADR-008).
"""

import json
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import MissionRecord, MissionStateCacheRecord
from app.schemas.domain import MissionState

logger = logging.getLogger(__name__)


class MissionRepository:
    """
    Async repository for MissionState persistence.

    Injected with an AsyncSession per request (via DatabaseMissionProvider).
    Stateless beyond the session reference — safe for concurrent use.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_state(
        self,
        mission_id: str,
        workflow_version: str,
        mock_mode: bool,
    ) -> Optional[MissionState]:
        """
        Returns the most recently persisted MissionState for the given compound
        key, or None if no record exists.

        Uses ORDER BY id DESC LIMIT 1 so if multiple records exist for the same
        key (e.g., after invalidate + re-execution without a delete), we always
        return the newest one.
        """
        mode_flag = "1" if mock_mode else "0"
        stmt = (
            select(MissionStateCacheRecord)
            .where(MissionStateCacheRecord.mission_id == mission_id)
            .where(MissionStateCacheRecord.workflow_version == workflow_version)
            .where(MissionStateCacheRecord.mock_mode == mode_flag)
            .order_by(MissionStateCacheRecord.id.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        record = result.scalar_one_or_none()

        if record is None:
            logger.debug(
                "MissionRepository: no persisted state found",
                extra={"mission_id": mission_id, "workflow_version": workflow_version},
            )
            return None

        logger.debug(
            "MissionRepository: state found",
            extra={"mission_id": mission_id, "record_id": record.id},
        )
        return MissionState.model_validate_json(record.state_blob)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def save_state(
        self,
        state: MissionState,
        workflow_version: str,
        mock_mode: bool,
    ) -> MissionStateCacheRecord:
        """
        Persists a MissionState as a JSON document.

        Does NOT replace existing records — it always inserts a new row.
        get_state() returns the newest row, so old rows become naturally stale.
        This append-only strategy preserves history and avoids UPDATE races.
        """
        mode_flag = "1" if mock_mode else "0"
        record = MissionStateCacheRecord(
            mission_id=state.mission_id,
            workflow_version=workflow_version,
            mock_mode=mode_flag,
            state_blob=state.model_dump_json(),
            executed_at=datetime.utcnow(),
        )
        self._session.add(record)
        await self._session.flush()  # Assigns PK without committing

        logger.info(
            "MissionRepository: state persisted",
            extra={
                "mission_id": state.mission_id,
                "record_id": record.id,
                "workflow_version": workflow_version,
            },
        )
        return record

    # ------------------------------------------------------------------
    # Invalidate
    # ------------------------------------------------------------------

    async def delete_state(
        self,
        mission_id: str,
        workflow_version: str,
        mock_mode: bool,
    ) -> int:
        """
        Removes all cached records for a given compound key.
        Called by DatabaseMissionProvider.invalidate() after a dispatcher
        decision updates the audit trail.

        Returns the number of rows deleted.
        """
        mode_flag = "1" if mock_mode else "0"
        stmt = (
            delete(MissionStateCacheRecord)
            .where(MissionStateCacheRecord.mission_id == mission_id)
            .where(MissionStateCacheRecord.workflow_version == workflow_version)
            .where(MissionStateCacheRecord.mock_mode == mode_flag)
        )
        result = await self._session.execute(stmt)
        deleted = result.rowcount

        logger.info(
            "MissionRepository: cache invalidated",
            extra={
                "mission_id": mission_id,
                "rows_deleted": deleted,
                "workflow_version": workflow_version,
            },
        )
        return deleted

    # ------------------------------------------------------------------
    # Module 07: Real Mission Data methods
    # ------------------------------------------------------------------

    async def get_mission(self, mission_id: str) -> Optional[MissionRecord]:
        """Returns a single MissionRecord by primary key, or None."""
        stmt = select(MissionRecord).where(MissionRecord.id == mission_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_missions(
        self,
        status: Optional[str] = None,
        assigned_dispatcher: Optional[str] = None,
    ) -> list[MissionRecord]:
        """
        Returns all MissionRecords, with optional filters.
        Returns [] when no records match — never raises.
        """
        stmt = select(MissionRecord)
        if status is not None:
            stmt = stmt.where(MissionRecord.status == status)
        if assigned_dispatcher is not None:
            stmt = stmt.where(MissionRecord.assigned_dispatcher == assigned_dispatcher)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def seed_missions(self, records: list[MissionRecord]) -> int:
        """
        Bulk-inserts MissionRecords. Caller is responsible for checking
        whether the table is empty before calling (idempotency guard).
        Returns the number of records inserted.
        """
        for record in records:
            self._session.add(record)
        await self._session.flush()
        logger.info("MissionRepository: seed_missions inserted", extra={"count": len(records)})
        return len(records)
