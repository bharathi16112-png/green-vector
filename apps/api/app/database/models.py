"""
ORM Models — Module 06

Two tables:
    mission_state_cache     — Persists serialised MissionState JSON documents.
    dispatcher_decisions    — Immutable audit log of all dispatcher decisions.

Design decisions:
- MissionState is stored as a single JSON blob (state_blob: Text).
  We do NOT map every field to a column. Pydantic owns the schema; SQLAlchemy
  owns the storage boundary. This follows the Module 06 spec explicitly.
- All timestamps are stored as UTC, naive datetime (no timezone column).
  Application code (Pydantic) carries timezone awareness at the boundary.
- dispatcher_decisions is APPEND-ONLY. No UPDATE or DELETE operations exist
  in the repository. This is enforced by convention, not DB constraint, to
  remain compatible with SQLite in development and Postgres in production.
- Both tables include created_at for audit purposes.
- workflow_version on both tables allows future queries like
  "show me all decisions made under v2.x" without parsing the JSON blob.
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


# ---------------------------------------------------------------------------
# MissionStateCacheRecord
# ---------------------------------------------------------------------------

class MissionStateCacheRecord(Base):
    """
    Persists a fully-executed MissionState as a JSON document.

    One row per (mission_id, workflow_version, mock_mode) tuple — matching
    the compound cache key from CachedMissionProvider so the behaviour is
    identical after the provider swap.

    state_blob:        MissionState.model_dump_json() output
    workflow_version:  settings.workflow_version at execution time
    mock_mode:         '1' or '0' — SQLite has no Boolean column type
    executed_at:       When the orchestration pipeline completed
    """

    __tablename__ = "mission_state_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    workflow_version: Mapped[str] = mapped_column(String(32), nullable=False)
    mock_mode: Mapped[str] = mapped_column(String(1), nullable=False, default="1")
    state_blob: Mapped[str] = mapped_column(Text, nullable=False)
    executed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    def __repr__(self) -> str:
        return (
            f"<MissionStateCacheRecord mission_id={self.mission_id!r} "
            f"workflow_version={self.workflow_version!r}>"
        )


# ---------------------------------------------------------------------------
# DispatcherDecisionRecord
# ---------------------------------------------------------------------------

class DispatcherDecisionRecord(Base):
    """
    Immutable audit record for every dispatcher decision.

    APPEND-ONLY: no record is ever updated or deleted.
    Each submission creates a new row, preserving the full decision history.

    audit_id:              Human-readable unique ID (AUD-XXXXXXXX) for traceability
    mission_id:            Which mission this decision belongs to
    execution_id:          The orchestration run that produced the recommendation
    workflow_version:      Workflow version at decision time
    decision:              APPROVE | REJECT | REQUEST_SCENARIO
    dispatcher:            Dispatcher identifier (name or system ID)
    notes:                 Free-text dispatcher notes
    recommendation_version: Version of the AI recommendation reviewed (e.g. "v3")
    llm_metadata_blob:     Optional JSON dump of LLMMetadata for the recommendation
    decided_at:            When the dispatcher submitted this decision
    created_at:            DB insert time
    """

    __tablename__ = "dispatcher_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    execution_id: Mapped[str] = mapped_column(String(64), nullable=False)
    workflow_version: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    dispatcher: Mapped[str] = mapped_column(String(128), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommendation_version: Mapped[str] = mapped_column(String(16), nullable=False, default="v3")
    llm_metadata_blob: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    def __repr__(self) -> str:
        return (
            f"<DispatcherDecisionRecord audit_id={self.audit_id!r} "
            f"mission_id={self.mission_id!r} decision={self.decision!r}>"
        )
