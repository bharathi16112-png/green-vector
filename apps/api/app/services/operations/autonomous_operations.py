from __future__ import annotations

from datetime import datetime
from typing import Any

from app.schemas.domain import (
    DecisionEnum,
    MissionState,
    Module08Approval,
    Module08Evaluation,
    Module08Recommendation,
    Module08Scenario,
)
from app.services.operations.evaluation import evaluate_module08
from app.services.operations.retrieval import KnowledgeRetrievalService


def _default_recommendations() -> list[Module08Recommendation]:
    return [
        Module08Recommendation(
            agent_name="Planner",
            recommendation="Fuel-optimized climb to FL370 with a 10-minute delay",
            evidence=["Weather window favors a higher-altitude path", "Fuel burn improves at FL370"],
            confidence=0.91,
        ),
        Module08Recommendation(
            agent_name="Safety",
            recommendation="Maintain lateral separation and verify NAT HLA constraints",
            evidence=["Safety rules remain compliant"],
            confidence=0.87,
        ),
        Module08Recommendation(
            agent_name="Reviewer",
            recommendation="Proceed with the balanced scenario after dispatcher approval",
            evidence=["Planner and safety inputs agree"],
            confidence=0.84,
        ),
    ]


def _default_scenarios() -> list[Module08Scenario]:
    return [
        Module08Scenario(name="Fuel Optimized", rationale="Minimizes fuel burn while preserving safety margins", rank=1),
        Module08Scenario(name="Time Optimized", rationale="Targets the earliest arrival with acceptable fuel cost", rank=2),
        Module08Scenario(name="Safety Optimized", rationale="Prioritizes weather and separation margins", rank=3),
        Module08Scenario(name="Contrail Optimized", rationale="Avoids high-probability ISSR regions", rank=4),
        Module08Scenario(name="Balanced Mission", rationale="Balances cost, risk, and schedule impact", rank=5),
    ]


def run_module08_workflow(state: MissionState) -> MissionState:
    """Create a collaboration payload for Module 08 without altering the core graph flow."""
    state.module08_recommendations = _default_recommendations()
    state.module08_scenarios = _default_scenarios()
    state.module08_approval = Module08Approval(status="PENDING", requested_at=datetime.utcnow())

    evidence = KnowledgeRetrievalService().retrieve("safety regulations")
    state.module08_evaluation = evaluate_module08(state, evidence)
    return state


def apply_dispatcher_decision(state: MissionState, decision: DecisionEnum, notes: str) -> MissionState:
    if state.module08_approval is None:
        state.module08_approval = Module08Approval(status="PENDING", requested_at=datetime.utcnow())

    if decision == DecisionEnum.APPROVE:
        state.module08_approval.status = "APPROVED"
    elif decision == DecisionEnum.REJECT:
        state.module08_approval.status = "REJECTED"
    else:
        state.module08_approval.status = "ALTERNATIVE_REQUESTED"

    state.module08_approval.review_notes = notes
    state.module08_approval.reviewed_at = datetime.utcnow()
    return state
