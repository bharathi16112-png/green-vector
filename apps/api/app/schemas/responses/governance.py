"""
Governance Response DTOs — Module 06

Presentation contracts for the governance endpoints:
    GET /api/v1/missions/{id}/decisions          → DecisionHistoryResponse
    GET /api/v1/missions/{id}/audit              → AuditHistoryResponse
    GET /api/v1/missions/{id}/governance         → MissionGovernanceSummary
    GET /api/v1/missions/{id}/recommendation-versions → RecommendationVersionsResponse

All DTOs are projected from persisted DispatcherDecisionRecord rows.
None expose raw ORM models — the mapper layer owns that transformation.

These are additive, backwards-compatible additions to the API surface.
No existing frontend contract changes.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Decision History
# ---------------------------------------------------------------------------

class DecisionRecordDTO(BaseModel):
    """
    A single persisted dispatcher decision — the public representation.
    Never exposes the raw ORM model or the LLM metadata blob.
    """
    audit_id: str
    mission_id: str
    execution_id: str
    workflow_version: str
    decision: str           # APPROVE | REJECT | REQUEST_SCENARIO
    dispatcher: str
    notes: str
    recommendation_version: str
    decided_at: datetime
    has_llm_metadata: bool  # True if LLM context was captured — no blob exposed here


class DecisionHistoryResponse(BaseModel):
    """Ordered chronological history of all decisions for a mission."""
    mission_id: str
    total_decisions: int
    decisions: list[DecisionRecordDTO]


# ---------------------------------------------------------------------------
# Audit History
# ---------------------------------------------------------------------------

class AuditEventDTO(BaseModel):
    """
    A single audit event — combines decision data with contextual metadata
    for the audit trail view.
    """
    audit_id: str
    sequence: int                   # 1-based position in mission history
    event_type: str                 # "DISPATCHER_DECISION"
    decision: str
    dispatcher: str
    notes: str
    workflow_version: str
    execution_id: str
    decided_at: datetime


class AuditHistoryResponse(BaseModel):
    """Complete, ordered audit history for a mission."""
    mission_id: str
    total_events: int
    events: list[AuditEventDTO]


# ---------------------------------------------------------------------------
# Recommendation Versions
# ---------------------------------------------------------------------------

class RecommendationVersionDTO(BaseModel):
    """
    One version of the AI recommendation as reviewed by a dispatcher.
    Links the recommendation version to the decision outcome.
    """
    recommendation_version: str
    reviewed_by: str
    decision_outcome: str       # APPROVE | REJECT | REQUEST_SCENARIO
    decided_at: datetime
    audit_id: str


class RecommendationVersionsResponse(BaseModel):
    """All recommendation versions reviewed for a mission."""
    mission_id: str
    total_versions: int
    versions: list[RecommendationVersionDTO]


# ---------------------------------------------------------------------------
# Mission Governance Summary
# ---------------------------------------------------------------------------

class MissionGovernanceSummary(BaseModel):
    """
    High-level governance summary for a mission.
    Surfaces at-a-glance metrics for the operations manager view.
    """
    mission_id: str
    flight_number: str
    total_decisions: int
    latest_decision: Optional[str]          # APPROVE | REJECT | REQUEST_SCENARIO | None
    latest_decision_by: Optional[str]
    latest_decision_at: Optional[datetime]
    workflow_version: str
    execution_id: str
    is_dispatched: bool                     # True if latest decision is APPROVE
    decision_history_count: int
    has_pending_review: bool                # True if no decisions recorded yet
