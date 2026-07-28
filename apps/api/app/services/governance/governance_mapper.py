"""
Governance Mapper — Module 06

Pure mapping functions: DispatcherDecisionRecord → governance DTOs.
No database access. No business logic. No side effects.

Follows the established mapper pattern (ADR-007):
    Repository rows → Mapper → DTO
"""

from app.database.models import DispatcherDecisionRecord
from app.schemas.domain import MissionState
from app.schemas.responses.governance import (
    AuditEventDTO,
    AuditHistoryResponse,
    DecisionHistoryResponse,
    DecisionRecordDTO,
    MissionGovernanceSummary,
    RecommendationVersionDTO,
    RecommendationVersionsResponse,
)


def map_record_to_decision_dto(record: DispatcherDecisionRecord) -> DecisionRecordDTO:
    """Maps a single ORM record to a DecisionRecordDTO."""
    return DecisionRecordDTO(
        audit_id=record.audit_id,
        mission_id=record.mission_id,
        execution_id=record.execution_id,
        workflow_version=record.workflow_version,
        decision=record.decision,
        dispatcher=record.dispatcher,
        notes=record.notes,
        recommendation_version=record.recommendation_version,
        decided_at=record.decided_at,
        has_llm_metadata=record.llm_metadata_blob is not None,
    )


def map_records_to_decision_history(
    mission_id: str,
    records: list[DispatcherDecisionRecord],
) -> DecisionHistoryResponse:
    """Maps an ordered list of ORM records to a DecisionHistoryResponse."""
    return DecisionHistoryResponse(
        mission_id=mission_id,
        total_decisions=len(records),
        decisions=[map_record_to_decision_dto(r) for r in records],
    )


def map_records_to_audit_history(
    mission_id: str,
    records: list[DispatcherDecisionRecord],
) -> AuditHistoryResponse:
    """Maps records to an AuditHistoryResponse with sequence numbers."""
    events = [
        AuditEventDTO(
            audit_id=record.audit_id,
            sequence=idx + 1,
            event_type="DISPATCHER_DECISION",
            decision=record.decision,
            dispatcher=record.dispatcher,
            notes=record.notes,
            workflow_version=record.workflow_version,
            execution_id=record.execution_id,
            decided_at=record.decided_at,
        )
        for idx, record in enumerate(records)
    ]
    return AuditHistoryResponse(
        mission_id=mission_id,
        total_events=len(events),
        events=events,
    )


def map_records_to_recommendation_versions(
    mission_id: str,
    records: list[DispatcherDecisionRecord],
) -> RecommendationVersionsResponse:
    """Maps records to a RecommendationVersionsResponse."""
    versions = [
        RecommendationVersionDTO(
            recommendation_version=record.recommendation_version,
            reviewed_by=record.dispatcher,
            decision_outcome=record.decision,
            decided_at=record.decided_at,
            audit_id=record.audit_id,
        )
        for record in records
    ]
    return RecommendationVersionsResponse(
        mission_id=mission_id,
        total_versions=len(versions),
        versions=versions,
    )


def map_state_and_records_to_governance_summary(
    state: MissionState,
    records: list[DispatcherDecisionRecord],
) -> MissionGovernanceSummary:
    """
    Derives a governance summary from MissionState + persisted decision records.

    MissionState provides flight context (flight_number, orchestrator metadata).
    Records provide decision history.
    """
    latest = records[-1] if records else None

    return MissionGovernanceSummary(
        mission_id=state.mission_id,
        flight_number=state.mission.flight_number if state.mission else "UNKNOWN",
        total_decisions=len(records),
        latest_decision=latest.decision if latest else None,
        latest_decision_by=latest.dispatcher if latest else None,
        latest_decision_at=latest.decided_at if latest else None,
        workflow_version=(
            state.orchestrator.workflow_version if state.orchestrator else "unknown"
        ),
        execution_id=(
            state.orchestrator.execution_id if state.orchestrator else "unknown"
        ),
        is_dispatched=latest.decision == "APPROVE" if latest else False,
        decision_history_count=len(records),
        has_pending_review=len(records) == 0,
    )
