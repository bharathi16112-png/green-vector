"""
Tests — DecisionRepository (Module 06)

Uses the shared `db_session` fixture from conftest.py (in-memory SQLite).
"""

import pytest
from datetime import datetime, timedelta

from app.database.models import DispatcherDecisionRecord
from app.repositories.decision_repository import DecisionRepository


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_record(
    audit_id: str,
    mission_id: str = "m-001",
    decision: str = "APPROVE",
    dispatcher: str = "J. Davies",
    offset_seconds: int = 0,
) -> DispatcherDecisionRecord:
    return DispatcherDecisionRecord(
        audit_id=audit_id,
        mission_id=mission_id,
        execution_id="GV-MSN-AAAAAAA",
        workflow_version="2.0.0-langgraph",
        decision=decision,
        dispatcher=dispatcher,
        notes="Test note",
        recommendation_version="v3",
        llm_metadata_blob=None,
        decided_at=datetime(2026, 1, 1, 12, 0, 0) + timedelta(seconds=offset_seconds),
    )


# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_save_decision_assigns_id(db_session):
    repo = DecisionRepository(db_session)
    record = _make_record("AUD-00000001")

    saved = await repo.save_decision(record)
    await db_session.commit()

    assert saved.id is not None
    assert saved.id >= 1


@pytest.mark.asyncio
async def test_save_decision_persists_all_fields(db_session):
    repo = DecisionRepository(db_session)
    record = _make_record("AUD-00000002", decision="REJECT", dispatcher="S. Parker")

    await repo.save_decision(record)
    await db_session.commit()

    records = await repo.get_decisions_for_mission("m-001")
    assert len(records) == 1
    assert records[0].decision == "REJECT"
    assert records[0].dispatcher == "S. Parker"
    assert records[0].audit_id == "AUD-00000002"


# ---------------------------------------------------------------------------
# Append-only — multiple decisions for same mission
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_multiple_decisions_are_all_retained(db_session):
    """Append-only: all records must survive, none overwritten."""
    repo = DecisionRepository(db_session)

    await repo.save_decision(_make_record("AUD-00000003", decision="REJECT", offset_seconds=0))
    await repo.save_decision(_make_record("AUD-00000004", decision="APPROVE", offset_seconds=60))
    await db_session.commit()

    records = await repo.get_decisions_for_mission("m-001")
    assert len(records) == 2
    decisions = [r.decision for r in records]
    assert "REJECT" in decisions
    assert "APPROVE" in decisions


@pytest.mark.asyncio
async def test_records_returned_in_chronological_order(db_session):
    repo = DecisionRepository(db_session)

    await repo.save_decision(_make_record("AUD-00000005", decision="REQUEST_SCENARIO", offset_seconds=0))
    await repo.save_decision(_make_record("AUD-00000006", decision="REJECT", offset_seconds=120))
    await repo.save_decision(_make_record("AUD-00000007", decision="APPROVE", offset_seconds=240))
    await db_session.commit()

    records = await repo.get_decisions_for_mission("m-001")
    assert len(records) == 3
    assert records[0].decision == "REQUEST_SCENARIO"
    assert records[1].decision == "REJECT"
    assert records[2].decision == "APPROVE"


# ---------------------------------------------------------------------------
# Latest decision
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_latest_decision_returns_most_recent(db_session):
    repo = DecisionRepository(db_session)

    await repo.save_decision(_make_record("AUD-00000008", decision="REJECT", offset_seconds=0))
    await repo.save_decision(_make_record("AUD-00000009", decision="APPROVE", offset_seconds=300))
    await db_session.commit()

    latest = await repo.get_latest_decision("m-001")
    assert latest is not None
    assert latest.decision == "APPROVE"
    assert latest.audit_id == "AUD-00000009"


@pytest.mark.asyncio
async def test_get_latest_decision_returns_none_when_no_decisions(db_session):
    repo = DecisionRepository(db_session)
    result = await repo.get_latest_decision("m-no-decisions")
    assert result is None


# ---------------------------------------------------------------------------
# Lookup by audit_id
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_by_audit_id_returns_correct_record(db_session):
    repo = DecisionRepository(db_session)
    await repo.save_decision(_make_record("AUD-FINDME01"))
    await repo.save_decision(_make_record("AUD-FINDME02"))
    await db_session.commit()

    found = await repo.get_by_audit_id("AUD-FINDME01")
    assert found is not None
    assert found.audit_id == "AUD-FINDME01"


@pytest.mark.asyncio
async def test_get_by_audit_id_returns_none_for_unknown(db_session):
    repo = DecisionRepository(db_session)
    result = await repo.get_by_audit_id("AUD-DOES-NOT-EXIST")
    assert result is None


# ---------------------------------------------------------------------------
# Count
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_count_decisions_for_mission(db_session):
    repo = DecisionRepository(db_session)

    await repo.save_decision(_make_record("AUD-COUNT001", mission_id="m-alpha"))
    await repo.save_decision(_make_record("AUD-COUNT002", mission_id="m-alpha"))
    await repo.save_decision(_make_record("AUD-COUNT003", mission_id="m-beta"))
    await db_session.commit()

    alpha_count = await repo.count_decisions_for_mission("m-alpha")
    beta_count = await repo.count_decisions_for_mission("m-beta")
    empty_count = await repo.count_decisions_for_mission("m-gamma")

    assert alpha_count == 2
    assert beta_count == 1
    assert empty_count == 0


# ---------------------------------------------------------------------------
# Mission isolation
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_decisions_are_isolated_by_mission_id(db_session):
    repo = DecisionRepository(db_session)

    await repo.save_decision(_make_record("AUD-ISO001", mission_id="m-001"))
    await repo.save_decision(_make_record("AUD-ISO002", mission_id="m-002"))
    await db_session.commit()

    m001_records = await repo.get_decisions_for_mission("m-001")
    m002_records = await repo.get_decisions_for_mission("m-002")

    assert len(m001_records) == 1
    assert m001_records[0].audit_id == "AUD-ISO001"
    assert len(m002_records) == 1
    assert m002_records[0].audit_id == "AUD-ISO002"
