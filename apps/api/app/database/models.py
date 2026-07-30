"""
ORM Models — Module 06 / Module 07

Tables:
    mission_state_cache     — Persists serialised MissionState JSON documents.
    dispatcher_decisions    — Immutable audit log of all dispatcher decisions.
    users                   — Dispatcher/supervisor/admin user accounts (Module 07).
    missions                — Real flight mission records (Module 07).

Design decisions:
- MissionState is stored as a single JSON blob (state_blob: JSONBText).
  JSONBText uses JSONB on PostgreSQL and Text on SQLite — transparent to callers.
- All timestamps are stored as UTC naive datetime (no timezone column).
  Application code (Pydantic) carries timezone awareness at the boundary.
- dispatcher_decisions is APPEND-ONLY. No UPDATE or DELETE operations exist
  in the repository.
- Both tables include created_at for audit purposes.
- workflow_version on both tables allows future queries like
  "show me all decisions made under v2.x" without parsing the JSON blob.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.database.session import Base


# ---------------------------------------------------------------------------
# JSONBText — dialect-aware JSON column (Module 07)
# Uses JSONB on PostgreSQL for indexing; falls back to Text on SQLite.
# ---------------------------------------------------------------------------

class JSONBText(TypeDecorator):
    """
    Stores JSON as JSONB on PostgreSQL and as Text on SQLite.
    Transparent to callers — always read/write plain strings.
    """
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(Text())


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
    state_blob: Mapped[str] = mapped_column(JSONBText, nullable=False)  # Module 07: was Text
    executed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    # Module 07: composite index for compound key lookups
    __table_args__ = (
        Index("ix_mission_state_cache_mission_version", "mission_id", "workflow_version"),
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


# ---------------------------------------------------------------------------
# UserRecord — Module 07
# ---------------------------------------------------------------------------

class UserRecord(Base):
    """
    Dispatcher / Supervisor / Administrator user account.

    Passwords are stored as bcrypt hashes — plaintext is never persisted.
    role values: DISPATCHER | SUPERVISOR | ADMINISTRATOR
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<UserRecord username={self.username!r} role={self.role!r}>"


# ---------------------------------------------------------------------------
# MissionRecord — Module 07
# ---------------------------------------------------------------------------

class MissionRecord(Base):
    """
    Real flight dispatch mission sourced from the operations database.

    Replaces the hardcoded generate_mock_missions() function.
    id:                   UUID string — callers supply this
    route:                JSONBText — list of RouteWaypoint dicts (nullable)
    execution_history:    JSONBText — list of execution summary dicts (nullable)
    scheduled_departure/arrival:  stored as UTC naive datetime
    """

    __tablename__ = "missions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    flight_number: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    origin: Mapped[str] = mapped_column(String(8), nullable=False)
    destination: Mapped[str] = mapped_column(String(8), nullable=False)
    aircraft_model: Mapped[str] = mapped_column(String(32), nullable=False)
    tail_number: Mapped[str] = mapped_column(String(16), nullable=False)
    scheduled_departure: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    scheduled_arrival: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    route: Mapped[str | None] = mapped_column(JSONBText, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT", index=True)
    assigned_dispatcher: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="Medium")
    weather_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    contrail_risk: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    contrail_impact_score: Mapped[float] = mapped_column(nullable=False, default=0.0)
    execution_history: Mapped[str | None] = mapped_column(JSONBText, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def __repr__(self) -> str:
        return (
            f"<MissionRecord id={self.id!r} flight={self.flight_number!r} "
            f"status={self.status!r}>"
        )
