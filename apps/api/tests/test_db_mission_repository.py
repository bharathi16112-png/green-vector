"""
Tests — MissionRepository (Module 06)

Verifies MissionState serialisation, persistence, retrieval, and deletion.
Uses the shared `db_session` fixture from conftest.py (in-memory SQLite).
The repository is injected directly with the test session — no patching needed.
"""

import pytest
from app.repositories.mission_repository import MissionRepository


# ---------------------------------------------------------------------------
# Save and retrieve
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_save_and_retrieve_state(db_session, mock_state):
    repo = MissionRepository(db_session)

    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    retrieved = await repo.get_state(
        mission_id=mock_state.mission_id,
        workflow_version="2.0.0",
        mock_mode=True,
    )

    assert retrieved is not None
    assert retrieved.mission_id == mock_state.mission_id


@pytest.mark.asyncio
async def test_get_state_returns_none_when_missing(db_session):
    repo = MissionRepository(db_session)

    result = await repo.get_state(
        mission_id="nonexistent-mission",
        workflow_version="2.0.0",
        mock_mode=True,
    )
    assert result is None


# ---------------------------------------------------------------------------
# Round-trip integrity
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_state_round_trip_preserves_recommendation(db_session, mock_state):
    """MissionState survives model_dump_json → model_validate_json round trip."""
    repo = MissionRepository(db_session)
    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    retrieved = await repo.get_state(
        mission_id=mock_state.mission_id,
        workflow_version="2.0.0",
        mock_mode=True,
    )

    assert retrieved.recommendation.confidence == mock_state.recommendation.confidence
    assert retrieved.tradeoff.fuel_delta_pct == mock_state.tradeoff.fuel_delta_pct
    assert len(retrieved.agents) == len(mock_state.agents)
    assert retrieved.explainability.summary == mock_state.explainability.summary


@pytest.mark.asyncio
async def test_state_round_trip_preserves_audit(db_session, mock_state):
    """AuditMetadata (including decisions list) must survive round-trip."""
    from datetime import datetime, UTC
    from app.schemas.domain import DecisionAuditEntry, DecisionEnum
    mock_state_with_decision = mock_state.model_copy(
        update={
            "audit": mock_state.audit.model_copy(
                update={
                    "decisions": [
                        DecisionAuditEntry(
                            decision=DecisionEnum.APPROVE,
                            notes="OK",
                            reviewer="J. Davies",
                            timestamp=datetime.now(UTC),
                            audit_id="AUD-TEST0001",
                        )
                    ]
                }
            )
        }
    )

    repo = MissionRepository(db_session)
    await repo.save_state(mock_state_with_decision, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    retrieved = await repo.get_state(
        mission_id=mock_state.mission_id,
        workflow_version="2.0.0",
        mock_mode=True,
    )
    assert len(retrieved.audit.decisions) == 1
    assert retrieved.audit.decisions[0].decision == "APPROVE"
    assert retrieved.audit.decisions[0].audit_id == "AUD-TEST0001"


# ---------------------------------------------------------------------------
# Delete / invalidate
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_delete_state_removes_record(db_session, mock_state):
    repo = MissionRepository(db_session)
    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    deleted = await repo.delete_state(
        mission_id=mock_state.mission_id,
        workflow_version="2.0.0",
        mock_mode=True,
    )
    await db_session.commit()

    assert deleted == 1

    result = await repo.get_state(
        mission_id=mock_state.mission_id,
        workflow_version="2.0.0",
        mock_mode=True,
    )
    assert result is None


@pytest.mark.asyncio
async def test_delete_returns_zero_when_no_record_exists(db_session, mock_state):
    repo = MissionRepository(db_session)
    deleted = await repo.delete_state(
        mission_id="nonexistent",
        workflow_version="2.0.0",
        mock_mode=True,
    )
    assert deleted == 0


# ---------------------------------------------------------------------------
# Compound key isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_workflow_version_isolation(db_session, mock_state):
    """Different workflow_version values must not cross-contaminate."""
    repo = MissionRepository(db_session)
    await repo.save_state(mock_state, workflow_version="1.0.0", mock_mode=True)
    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    v1 = await repo.get_state(mock_state.mission_id, "1.0.0", True)
    v2 = await repo.get_state(mock_state.mission_id, "2.0.0", True)
    v3 = await repo.get_state(mock_state.mission_id, "3.0.0", True)

    assert v1 is not None
    assert v2 is not None
    assert v3 is None


@pytest.mark.asyncio
async def test_mock_mode_isolation(db_session, mock_state):
    """mock_mode=True and mock_mode=False records must not overlap."""
    repo = MissionRepository(db_session)
    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    result_mock = await repo.get_state(mock_state.mission_id, "2.0.0", True)
    result_live = await repo.get_state(mock_state.mission_id, "2.0.0", False)

    assert result_mock is not None
    assert result_live is None


# ---------------------------------------------------------------------------
# Newest record returned when multiple exist
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_save_multiple_returns_newest(db_session, mock_state):
    """get_state() always returns the most recent row (ORDER BY id DESC LIMIT 1)."""
    repo = MissionRepository(db_session)

    # Save twice — both under same compound key
    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.flush()

    await repo.save_state(mock_state, workflow_version="2.0.0", mock_mode=True)
    await db_session.commit()

    # Should return the newest and not raise
    retrieved = await repo.get_state(mock_state.mission_id, "2.0.0", True)
    assert retrieved is not None
    assert retrieved.mission_id == mock_state.mission_id
