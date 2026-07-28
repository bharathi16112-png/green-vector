"""
Tests — Governance Mapper (Module 06)

Verifies that governance_mapper produces correct DTOs from ORM records
and MissionState. All tests call pure functions directly — no DB, no HTTP.
"""

import pytest
from datetime import datetime, timedelta

from app.database.models import DispatcherDecisionRecord
from app.services.governance.governance_mapper import (
    map_record_to_decision_dto,
    map_records_to_audit_history,
    map_records_to_decision_history,
    map_records_to_recommendation_versions,
    map_state_and_records_to_governance_summary,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _record(
    audit_id: str,
    mission_id: str = "m-001",
    decision: str = "APPROVE",
    dispatcher: str = "J. Davies",
    offset_seconds: int = 0,
    has_llm: bool = False,
) -> DispatcherDecisionRecord:
    r = DispatcherDecisionRecord(
        audit_id=audit_id,
        mission_id=mission_id,
        execution_id="GV-MSN-AABBCC1",
        workflow_version="2.0.0-langgraph",
        decision=decision,
        dispatcher=dispatcher,
        notes="Test notes.",
        recommendation_version="v3",
        llm_metadata_blob='{"model": "gemini-2.0-flash"}' if has_llm else None,
        decided_at=datetime(2026, 1, 1, 12, 0, 0) + timedelta(seconds=offset_seconds),
    )
    return r


# ---------------------------------------------------------------------------
# map_record_to_decision_dto
# ---------------------------------------------------------------------------

def test_decision_dto_maps_all_fields():
    record = _record("AUD-MAP0001", decision="REJECT", dispatcher="S. Parker")
    dto = map_record_to_decision_dto(record)

    assert dto.audit_id == "AUD-MAP0001"
    assert dto.decision == "REJECT"
    assert dto.dispatcher == "S. Parker"
    assert dto.mission_id == "m-001"
    assert dto.workflow_version == "2.0.0-langgraph"
    assert dto.recommendation_version == "v3"


def test_decision_dto_has_llm_metadata_flag_true_when_blob_present():
    record = _record("AUD-LLM0001", has_llm=True)
    dto = map_record_to_decision_dto(record)
    assert dto.has_llm_metadata is True


def test_decision_dto_has_llm_metadata_flag_false_when_blob_absent():
    record = _record("AUD-LLM0002", has_llm=False)
    dto = map_record_to_decision_dto(record)
    assert dto.has_llm_metadata is False


# ---------------------------------------------------------------------------
# map_records_to_decision_history
# ---------------------------------------------------------------------------

def test_decision_history_total_count():
    records = [
        _record("AUD-DH001", offset_seconds=0),
        _record("AUD-DH002", offset_seconds=60),
        _record("AUD-DH003", offset_seconds=120),
    ]
    response = map_records_to_decision_history("m-001", records)
    assert response.total_decisions == 3
    assert len(response.decisions) == 3


def test_decision_history_empty():
    response = map_records_to_decision_history("m-001", [])
    assert response.total_decisions == 0
    assert response.decisions == []


def test_decision_history_mission_id_propagated():
    response = map_records_to_decision_history("m-XYZ", [_record("AUD-DH004")])
    assert response.mission_id == "m-XYZ"


# ---------------------------------------------------------------------------
# map_records_to_audit_history
# ---------------------------------------------------------------------------

def test_audit_history_events_have_sequential_sequence_numbers():
    records = [
        _record("AUD-AH001", offset_seconds=0),
        _record("AUD-AH002", offset_seconds=60),
        _record("AUD-AH003", offset_seconds=120),
    ]
    response = map_records_to_audit_history("m-001", records)
    sequences = [e.sequence for e in response.events]
    assert sequences == [1, 2, 3]


def test_audit_history_event_type_is_dispatcher_decision():
    records = [_record("AUD-AH004")]
    response = map_records_to_audit_history("m-001", records)
    assert response.events[0].event_type == "DISPATCHER_DECISION"


def test_audit_history_total_events():
    records = [_record("AUD-AH005"), _record("AUD-AH006")]
    response = map_records_to_audit_history("m-001", records)
    assert response.total_events == 2


# ---------------------------------------------------------------------------
# map_records_to_recommendation_versions
# ---------------------------------------------------------------------------

def test_recommendation_versions_maps_version_and_outcome():
    records = [
        _record("AUD-RV001", decision="REQUEST_SCENARIO", offset_seconds=0),
        _record("AUD-RV002", decision="APPROVE", offset_seconds=300),
    ]
    response = map_records_to_recommendation_versions("m-001", records)
    assert response.total_versions == 2
    assert response.versions[0].decision_outcome == "REQUEST_SCENARIO"
    assert response.versions[1].decision_outcome == "APPROVE"
    assert response.versions[1].audit_id == "AUD-RV002"


def test_recommendation_versions_recommendation_version_field():
    records = [_record("AUD-RV003")]
    response = map_records_to_recommendation_versions("m-001", records)
    assert response.versions[0].recommendation_version == "v3"


# ---------------------------------------------------------------------------
# map_state_and_records_to_governance_summary
# ---------------------------------------------------------------------------

def test_governance_summary_no_decisions_has_pending_review(mock_state):
    response = map_state_and_records_to_governance_summary(mock_state, [])
    assert response.has_pending_review is True
    assert response.is_dispatched is False
    assert response.latest_decision is None
    assert response.total_decisions == 0


def test_governance_summary_approved_is_dispatched(mock_state):
    records = [_record("AUD-GOV001", decision="APPROVE")]
    response = map_state_and_records_to_governance_summary(mock_state, records)
    assert response.is_dispatched is True
    assert response.has_pending_review is False
    assert response.latest_decision == "APPROVE"


def test_governance_summary_rejected_is_not_dispatched(mock_state):
    records = [_record("AUD-GOV002", decision="REJECT")]
    response = map_state_and_records_to_governance_summary(mock_state, records)
    assert response.is_dispatched is False
    assert response.latest_decision == "REJECT"


def test_governance_summary_uses_latest_of_multiple_decisions(mock_state):
    records = [
        _record("AUD-GOV003", decision="REJECT", offset_seconds=0),
        _record("AUD-GOV004", decision="APPROVE", offset_seconds=300),
    ]
    response = map_state_and_records_to_governance_summary(mock_state, records)
    assert response.latest_decision == "APPROVE"
    assert response.is_dispatched is True
    assert response.decision_history_count == 2


def test_governance_summary_mission_id_and_flight_number(mock_state):
    response = map_state_and_records_to_governance_summary(mock_state, [])
    assert response.mission_id == mock_state.mission_id
    assert response.flight_number == mock_state.mission.flight_number


def test_governance_summary_workflow_version_from_orchestrator(mock_state):
    response = map_state_and_records_to_governance_summary(mock_state, [])
    assert response.workflow_version == mock_state.orchestrator.workflow_version


def test_governance_summary_execution_id_from_orchestrator(mock_state):
    response = map_state_and_records_to_governance_summary(mock_state, [])
    assert response.execution_id == mock_state.orchestrator.execution_id
