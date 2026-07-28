"""
Governance Service — Module 06

Returns a mission governance summary combining MissionState context
with persisted decision history.

Flow:
    Router
      → get_governance_summary()
      → mission_provider.get_state()    [current MissionState]
      → DecisionRepository              [persisted decisions]
      → governance_mapper               [pure projection]
      → MissionGovernanceSummary DTO
"""

import logging

from app.database.session import SessionLocal
from app.repositories.decision_repository import DecisionRepository
from app.schemas.responses.governance import MissionGovernanceSummary
from app.services.mission_provider import mission_provider
from .governance_mapper import map_state_and_records_to_governance_summary

logger = logging.getLogger(__name__)


async def get_governance_summary(mission_id: str) -> MissionGovernanceSummary:
    """
    Returns a high-level governance summary for a mission.

    Combines:
    - MissionState (via MissionProvider — consistent with all other services)
    - DispatcherDecisionRecord list (via DecisionRepository — persistent source)

    MissionProvider is used here so the service never bypasses the gateway
    contract established in ADR-008.
    """
    # Flight context from MissionProvider (consistent with timeline, decision services)
    state = await mission_provider.get_state(mission_id)

    # Decision history from repository (source of truth for governance)
    async with SessionLocal() as session:
        repo = DecisionRepository(session)
        records = await repo.get_decisions_for_mission(mission_id)

    logger.info(
        "Governance summary retrieved",
        extra={
            "mission_id": mission_id,
            "decisions": len(records),
            "is_dispatched": records[-1].decision == "APPROVE" if records else False,
        },
    )
    return map_state_and_records_to_governance_summary(state, records)
