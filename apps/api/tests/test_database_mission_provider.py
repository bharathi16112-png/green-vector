"""
Tests — DatabaseMissionProvider (Module 06 / Module 07)

Verifies that DatabaseMissionProvider correctly:
  - Returns persisted state on a DB hit (no orchestration re-execution)
  - Executes orchestration on a DB miss and persists the result
  - await_invalidate() → next call triggers re-execution and re-persistence
  - Compound key (workflow_version, mock_mode) isolation
  - State round-trip preserves critical fields
  - Raises HTTP 404 when the MissionRecord does not exist (Module 07)

All DB interactions use an in-memory SQLite database.
Orchestration is mocked to keep tests fast and deterministic.

Patch targets:
  - app.services.mission_provider.SessionLocal   — the imported name used by the provider
  - app.services.mission_provider.run_mission_orchestration — same module import
"""

from datetime import datetime, UTC, timedelta

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.database.models import MissionRecord
from app.database.session import Base
from app.services.mission_provider import DatabaseMissionProvider


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def in_memory_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def test_factory(in_memory_engine):
    return async_sessionmaker(
        bind=in_memory_engine, class_=AsyncSession, expire_on_commit=False
    )


@pytest_asyncio.fixture
async def seeded_factory(in_memory_engine):
    """
    Returns a session factory whose DB already contains a MissionRecord for
    'mission_id = m-test-full'.  Tests that exercise the DB-MISS → orchestration
    path require this record so the new 404 guard does not fire.
    """
    now = datetime.now(UTC).replace(tzinfo=None)  # SQLite stores naive datetimes
    record = MissionRecord(
        id="m-test-full",
        flight_number="GV001",
        origin="LHR",
        destination="JFK",
        aircraft_model="A350",
        tail_number="G-XWBA",
        scheduled_departure=now + timedelta(hours=2),
        scheduled_arrival=now + timedelta(hours=10),
        status="PENDING_REVIEW",
        assigned_dispatcher="J. Doe",
        priority="High",
        contrail_risk="HIGH",
        contrail_impact_score=0.8,
    )
    factory = async_sessionmaker(
        bind=in_memory_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with factory() as session:
        session.add(record)
        await session.commit()
    return factory


# ---------------------------------------------------------------------------
# DB Miss → orchestration executes → state persisted
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_db_miss_triggers_orchestration(seeded_factory, mock_state):
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()
        result = await prov.get_state("m-test-full")

    mock_orchestrate.assert_called_once_with("m-test-full")
    assert result.mission_id == mock_state.mission_id


@pytest.mark.asyncio
async def test_db_hit_skips_orchestration(seeded_factory, mock_state):
    """Second call reads from DB — orchestration must not run again."""
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()

        # First call — DB miss, orchestration runs and persists
        await prov.get_state("m-test-full")
        assert mock_orchestrate.call_count == 1

        # Second call — DB hit, no orchestration
        result2 = await prov.get_state("m-test-full")
        assert mock_orchestrate.call_count == 1

    assert result2.mission_id == mock_state.mission_id


# ---------------------------------------------------------------------------
# Module 07: 404 when MissionRecord does not exist
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_state_raises_404_when_mission_record_missing(test_factory, mock_state):
    """get_state() must raise HTTP 404 when the MissionRecord is absent from the missions table."""
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", test_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()
        with pytest.raises(HTTPException) as exc_info:
            await prov.get_state("nonexistent-mission")

    assert exc_info.value.status_code == 404
    assert "nonexistent-mission" in exc_info.value.detail
    mock_orchestrate.assert_not_called()


# ---------------------------------------------------------------------------
# await_invalidate → re-execution
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_await_invalidate_triggers_re_execution(seeded_factory, mock_state):
    """After invalidation, the next get_state() must re-execute orchestration."""
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()

        await prov.get_state("m-test-full")
        assert mock_orchestrate.call_count == 1

        await prov.await_invalidate("m-test-full")

        await prov.get_state("m-test-full")
        assert mock_orchestrate.call_count == 2


# ---------------------------------------------------------------------------
# Compound key isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_different_workflow_versions_do_not_share_cache(seeded_factory, mock_state):
    from app.core.config import settings

    mock_orchestrate = AsyncMock(return_value=mock_state)
    original_version = settings.workflow_version

    try:
        with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
             patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
            prov = DatabaseMissionProvider()

            settings.workflow_version = "1.0.0"
            await prov.get_state("m-test-full")
            assert mock_orchestrate.call_count == 1

            # Changing workflow_version means a different compound key — must miss
            settings.workflow_version = "2.0.0"
            await prov.get_state("m-test-full")
            assert mock_orchestrate.call_count == 2
    finally:
        settings.workflow_version = original_version


# ---------------------------------------------------------------------------
# State round-trip
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_persisted_state_round_trip_preserves_recommendation(seeded_factory, mock_state):
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()

        await prov.get_state("m-test-full")          # writes to DB
        result = await prov.get_state("m-test-full")  # reads from DB — no orchestration

    assert mock_orchestrate.call_count == 1
    assert result.recommendation is not None
    assert result.recommendation.confidence == mock_state.recommendation.confidence
    assert result.tradeoff.fuel_delta_pct == mock_state.tradeoff.fuel_delta_pct
    assert len(result.agents) == len(mock_state.agents)


@pytest.mark.asyncio
async def test_persisted_state_round_trip_preserves_explainability(seeded_factory, mock_state):
    mock_orchestrate = AsyncMock(return_value=mock_state)

    with patch("app.services.mission_provider.SessionLocal", seeded_factory), \
         patch("app.services.mission_provider.run_mission_orchestration", mock_orchestrate):
        prov = DatabaseMissionProvider()
        await prov.get_state("m-test-full")
        result = await prov.get_state("m-test-full")

    assert result.explainability is not None
    assert result.explainability.summary == mock_state.explainability.summary
    assert len(result.explainability.evidence) == len(mock_state.explainability.evidence)
