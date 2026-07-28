"""
Tests — Decision Persistence end-to-end (Module 06)

Tests the full submit_dispatcher_decision() flow:
  - Decision record is persisted to DB
  - MissionState audit.decisions is updated and re-persisted
  - DecisionResponse contains a valid audit_id
  - Multiple decisions append, never overwrite

Patch targets:
  - app.services.orchestrators.mission_orchestrator.SessionLocal
  - app.services.orchestrators.mission_orchestrator._get_mission_provider
    (patchable getter that returns a mock provider — breaks circular import)
"""

import pytest
import pytest_asyncio
from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.database.session import Base
from app.schemas.domain import DispatcherDecision, DecisionEnum
from app.services.orchestrators.mission_orchestrator import submit_dispatcher_decision


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_factory(db_engine):
    return async_sessionmaker(
        bind=db_engine, class_=AsyncSession, expire_on_commit=False
    )


def _approve_decision() -> DispatcherDecision:
    return DispatcherDecision(
        decision=DecisionEnum.APPROVE,
        notes="Approved — climate benefit justified.",
        reviewer="J. Davies",
        timestamp=datetime.now(UTC),
    )


def _reject_decision() -> DispatcherDecision:
    return DispatcherDecision(
        decision=DecisionEnum.REJECT,
        notes="Reject — fuel penalty too high for this leg.",
        reviewer="S. Parker",
        timestamp=datetime.now(UTC),
    )


def _mock_provider(state):
    """Returns a mock MissionProvider that returns `state` from get_state."""
    provider = MagicMock()
    provider.get_state = AsyncMock(return_value=state)
    provider.invalidate = MagicMock()
    return provider


# ---------------------------------------------------------------------------
# Response contract
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_submit_returns_valid_decision_response(db_factory, mock_state):
    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        response = await submit_dispatcher_decision("m-001", _approve_decision())

    assert response.mission_id == "m-001"
    assert response.decision == DecisionEnum.APPROVE
    assert response.status == "RECORDED"
    assert response.audit_id.startswith("AUD-")
    assert len(response.audit_id) == 12   # "AUD-" + 8 hex chars


@pytest.mark.asyncio
async def test_submit_audit_id_is_unique_per_call(db_factory, mock_state):
    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        r1 = await submit_dispatcher_decision("m-001", _approve_decision())
        r2 = await submit_dispatcher_decision("m-001", _reject_decision())

    assert r1.audit_id != r2.audit_id


# ---------------------------------------------------------------------------
# DB persistence
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_decision_is_persisted_to_db(db_factory, mock_state):
    from app.repositories.decision_repository import DecisionRepository

    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        response = await submit_dispatcher_decision("m-001", _approve_decision())

    async with db_factory() as session:
        repo = DecisionRepository(session)
        record = await repo.get_by_audit_id(response.audit_id)

    assert record is not None
    assert record.mission_id == "m-001"
    assert record.decision == "APPROVE"
    assert record.dispatcher == "J. Davies"


@pytest.mark.asyncio
async def test_decision_notes_are_persisted(db_factory, mock_state):
    from app.repositories.decision_repository import DecisionRepository

    decision = DispatcherDecision(
        decision=DecisionEnum.REJECT,
        notes="Wind speed too high for alternate routing.",
        reviewer="T. Morgan",
        timestamp=datetime.now(UTC),
    )

    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        response = await submit_dispatcher_decision("m-001", decision)

    async with db_factory() as session:
        repo = DecisionRepository(session)
        record = await repo.get_by_audit_id(response.audit_id)

    assert record.notes == "Wind speed too high for alternate routing."
    assert record.dispatcher == "T. Morgan"


@pytest.mark.asyncio
async def test_multiple_decisions_are_all_in_db(db_factory, mock_state):
    from app.repositories.decision_repository import DecisionRepository

    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        await submit_dispatcher_decision("m-multi", _reject_decision())
        await submit_dispatcher_decision("m-multi", _approve_decision())

    async with db_factory() as session:
        repo = DecisionRepository(session)
        records = await repo.get_decisions_for_mission("m-multi")

    assert len(records) == 2
    decisions = {r.decision for r in records}
    assert "APPROVE" in decisions
    assert "REJECT" in decisions


# ---------------------------------------------------------------------------
# audit.decisions updated on persisted MissionState
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_audit_decisions_updated_in_persisted_state(db_factory, mock_state):
    """
    The MissionState re-persisted after a decision must contain that decision
    in audit.decisions with the correct canonical keys.
    """
    from app.repositories.mission_repository import MissionRepository
    from app.core.config import settings

    with patch("app.services.orchestrators.mission_orchestrator.SessionLocal", db_factory), \
         patch("app.services.orchestrators.mission_orchestrator._get_mission_provider",
               return_value=_mock_provider(mock_state)):

        response = await submit_dispatcher_decision("m-test-full", _approve_decision())

    async with db_factory() as session:
        repo = MissionRepository(session)
        updated_state = await repo.get_state(
            mission_id="m-test-full",
            workflow_version=settings.workflow_version,
            mock_mode=settings.mock_mode,
        )

    assert updated_state is not None
    assert len(updated_state.audit.decisions) == 1
    d = updated_state.audit.decisions[0]
    assert d["decision"] == "APPROVE"
    assert d["audit_id"] == response.audit_id
    assert d["reviewer"] == "J. Davies"
    assert d["notes"] == "Approved — climate benefit justified."
