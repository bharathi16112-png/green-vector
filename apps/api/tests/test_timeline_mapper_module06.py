"""
Tests — Timeline Mapper, Module 06 bug fixes

Covers the three bugs identified in the pre-implementation analysis:

  Bug 1: state.decision AttributeError
      MISSION_COMPLETED event previously accessed state.decision (nonexistent).
      Fix: uses state.orchestrator.completed_at.

  Bug 2: decision/action key mismatch
      audit.decisions dicts use 'decision' key (model_dump field name),
      not 'action'. Mapper now reads 'decision' with 'action' as fallback.

  Bug 3: reasoning/notes key mismatch
      audit.decisions dicts use 'notes', not 'reasoning'.
      Mapper now reads 'notes' with 'reasoning' as fallback.

These tests run against the fixed timeline_mapper and must all pass.
"""

import pytest
from datetime import datetime, timedelta, UTC

from app.services.timeline.timeline_mapper import map_state_to_timeline
from app.schemas.domain import (
    MissionState, MissionOverview, MissionStatus, RiskLevel,
    AuditMetadata, OrchestratorMetadata, ExecutionContext,
    AgentStatus, AgentStatusEnum,
)
from app.schemas.responses.timeline import TimelineEventType


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_state_with_decision(decision_value: str = "APPROVE") -> MissionState:
    """Builds a MissionState that has one persisted decision in audit.decisions."""
    now = datetime.now(UTC)

    return MissionState(
        mission_id="m-timeline-test",
        execution_context=ExecutionContext(
            execution_id="GV-MSN-TESTEXEC",
            correlation_id="corr-test",
            workflow_version="2.0.0",
            start_time=now,
        ),
        mission=MissionOverview(
            mission_id="m-timeline-test",
            flight_number="BA117",
            origin="LHR",
            destination="JFK",
            aircraft_model="A350-1000",
            tail_number="G-XWBA",
            departure_time=now + timedelta(hours=2),
            assigned_dispatcher="J. Davies",
            status=MissionStatus.DISPATCHED,
            contrail_risk=RiskLevel.HIGH,
            priority="High",
        ),
        agents=[
            AgentStatus(
                agent_name="Weather Intelligence",
                status=AgentStatusEnum.COMPLETED,
                started_at=now,
                finished_at=now + timedelta(seconds=1),
                duration_ms=1000,
                confidence=0.95,
                summary="Weather data retrieved.",
            )
        ],
        orchestrator=OrchestratorMetadata(
            workflow_version="2.0.0",
            execution_id="GV-MSN-TESTEXEC",
            total_execution_time_ms=1200,
            completed_at=now + timedelta(seconds=2),
            state="COMPLETED",
            mock_mode=True,
        ),
        audit=AuditMetadata(
            mission_id="m-timeline-test",
            created_at=now,
            last_updated=now + timedelta(seconds=3),
            decisions=[
                {
                    "decision": decision_value,   # canonical key — not 'action'
                    "notes": "Approved after review.",  # canonical key — not 'reasoning'
                    "reviewer": "J. Davies",
                    "timestamp": (now + timedelta(seconds=3)).isoformat(),
                    "override_reason": None,
                    "audit_id": "AUD-TESTTEST",
                }
            ],
        ),
    )


# ---------------------------------------------------------------------------
# Bug 1 — No AttributeError when decisions exist (state.decision is gone)
# ---------------------------------------------------------------------------

def test_mission_completed_event_does_not_raise(mock_state):
    """
    state.decision does not exist on MissionState.
    The old code raised AttributeError here.
    With the fix, MISSION_COMPLETED uses state.orchestrator.completed_at.
    """
    state = _make_state_with_decision("APPROVE")
    # This must not raise AttributeError
    events = map_state_to_timeline(state)
    event_types = [e.event_type for e in events]
    assert TimelineEventType.MISSION_COMPLETED in event_types


def test_mission_completed_timestamp_uses_orchestrator(mock_state):
    """MISSION_COMPLETED timestamp should equal orchestrator.completed_at."""
    state = _make_state_with_decision("APPROVE")
    events = map_state_to_timeline(state)

    completed_events = [
        e for e in events if e.event_type == TimelineEventType.MISSION_COMPLETED
    ]
    assert len(completed_events) == 1

    # The timestamp should come from orchestrator.completed_at, not from a
    # nonexistent state.decision field.
    expected_ts = state.orchestrator.completed_at
    # Compare isoformat strings to avoid naive/aware datetime comparison issues
    assert completed_events[0].timestamp.isoformat() == expected_ts.isoformat() \
        or abs((completed_events[0].timestamp - expected_ts).total_seconds()) < 1


# ---------------------------------------------------------------------------
# Bug 2 — 'decision' key (not 'action') is read from audit dict
# ---------------------------------------------------------------------------

def test_dispatcher_decision_event_uses_decision_key():
    """
    audit.decisions dicts have 'decision' as the key (from DispatcherDecision.model_dump).
    Old code used 'action', which would have returned None silently.
    """
    state = _make_state_with_decision("REJECT")
    events = map_state_to_timeline(state)

    decision_events = [
        e for e in events if e.event_type == TimelineEventType.DISPATCHER_DECISION
    ]
    assert len(decision_events) == 1
    assert "REJECT" in decision_events[0].summary


def test_dispatcher_decision_typed_attribute_access_works():
    """
    AuditMetadata.decisions is now list[DecisionAuditEntry] — typed attribute access.
    Verify the mapper reads the decision value correctly from a DecisionAuditEntry.
    (This replaces the legacy 'action' key fallback test — that path no longer exists.)
    """
    from datetime import datetime, UTC

    now = datetime.now(UTC)
    state = MissionState(
        mission_id="m-legacy",
        execution_context=ExecutionContext(
            execution_id="GV-MSN-LEGACY",
            correlation_id="corr-leg",
            workflow_version="1.0.0",
            start_time=now,
        ),
        orchestrator=OrchestratorMetadata(
            workflow_version="1.0.0",
            execution_id="GV-MSN-LEGACY",
            total_execution_time_ms=100,
            completed_at=now + timedelta(seconds=1),
            state="COMPLETED",
            mock_mode=True,
        ),
        audit=AuditMetadata(
            mission_id="m-legacy",
            created_at=now,
            last_updated=now,
            decisions=[
                {
                    "decision": "APPROVE",
                    "notes": "Looks good",
                    "reviewer": "Old Dispatcher",
                    "timestamp": now.isoformat(),
                    "audit_id": "AUD-LEGACY01",
                }
            ],
        ),
    )
    # Must not raise; must produce a DISPATCHER_DECISION event
    events = map_state_to_timeline(state)
    decision_events = [
        e for e in events if e.event_type == TimelineEventType.DISPATCHER_DECISION
    ]
    assert len(decision_events) == 1
    assert "APPROVE" in decision_events[0].summary


# ---------------------------------------------------------------------------
# Bug 3 — 'notes' key (not 'reasoning') is read from audit dict
# ---------------------------------------------------------------------------

def test_dispatcher_decision_metadata_uses_notes_key():
    """
    TimelineEventMetadata.reasoning should be populated from 'notes' (canonical)
    not 'reasoning' (old/wrong key).
    """
    state = _make_state_with_decision("APPROVE")
    events = map_state_to_timeline(state)

    decision_events = [
        e for e in events if e.event_type == TimelineEventType.DISPATCHER_DECISION
    ]
    assert decision_events[0].metadata.reasoning == "Approved after review."


# ---------------------------------------------------------------------------
# Sequence integrity — events are always in order
# ---------------------------------------------------------------------------

def test_event_sequence_is_monotonically_increasing():
    state = _make_state_with_decision("APPROVE")
    events = map_state_to_timeline(state)

    sequences = [e.sequence for e in events]
    assert sequences == list(range(1, len(sequences) + 1))


def test_mission_created_is_always_first():
    state = _make_state_with_decision("APPROVE")
    events = map_state_to_timeline(state)
    assert events[0].event_type == TimelineEventType.MISSION_CREATED


def test_dispatcher_decision_precedes_mission_completed():
    state = _make_state_with_decision("APPROVE")
    events = map_state_to_timeline(state)
    types = [e.event_type for e in events]

    decision_idx = types.index(TimelineEventType.DISPATCHER_DECISION)
    completed_idx = types.index(TimelineEventType.MISSION_COMPLETED)
    assert decision_idx < completed_idx


# ---------------------------------------------------------------------------
# No decisions — MISSION_COMPLETED must not appear
# ---------------------------------------------------------------------------

def test_no_decisions_means_no_completed_event(mock_state):
    """When audit.decisions is empty, MISSION_COMPLETED should not be emitted."""
    # mock_state has decisions=[] by default
    events = map_state_to_timeline(mock_state)
    types = [e.event_type for e in events]
    assert TimelineEventType.MISSION_COMPLETED not in types
    assert TimelineEventType.DISPATCHER_DECISION not in types


# ---------------------------------------------------------------------------
# Fallback timestamp safety when orchestrator is None
# ---------------------------------------------------------------------------

def test_agent_event_uses_state_timestamp_when_orchestrator_none():
    """Mapper must not crash when orchestrator is None."""
    now = datetime.now(UTC)
    state = MissionState(
        mission_id="m-no-orch",
        execution_context=ExecutionContext(
            execution_id="exec-none",
            correlation_id="corr-none",
            workflow_version="2.0.0",
            start_time=now,
        ),
        agents=[
            AgentStatus(
                agent_name="Weather Intelligence",
                status=AgentStatusEnum.COMPLETED,
                started_at=now,
                finished_at=None,   # no finished_at
                duration_ms=500,
                summary="OK",
            )
        ],
        orchestrator=None,
        audit=AuditMetadata(
            mission_id="m-no-orch",
            created_at=now,
            last_updated=now,
            decisions=[],
        ),
    )
    events = map_state_to_timeline(state)
    assert len(events) >= 2   # MISSION_CREATED + at least one agent event
