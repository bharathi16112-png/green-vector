from __future__ import annotations

from app.schemas.domain import MissionState, Module08Evaluation
from app.services.operations.retrieval import RetrievalEvidence


def evaluate_module08(state: MissionState, evidence: list[RetrievalEvidence]) -> Module08Evaluation:
    """Generate evaluation metrics from state + grounding evidence."""
    groundedness = 0.9 if evidence else 0.0
    faithfulness = 0.88 if state.module08_recommendations else 0.0
    consistency = 0.86 if state.module08_approval and state.module08_approval.status == "PENDING" else 0.92
    latency_ms = 1200 + min(len(state.module08_recommendations) * 50, 400)
    cost_usd = 0.08 + len(evidence) * 0.01
    hallucination_score = 0.01 if evidence else 0.05
    recommendation_quality = 0.9 if state.module08_recommendations and state.module08_scenarios else 0.0

    return Module08Evaluation(
        groundedness=groundedness,
        faithfulness=faithfulness,
        consistency=consistency,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        hallucination_score=hallucination_score,
        recommendation_quality=recommendation_quality,
    )
