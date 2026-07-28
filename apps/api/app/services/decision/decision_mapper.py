from app.schemas.domain import MissionState, DecisionEnum, ExplainabilityEvidence
from app.schemas.responses.decision import (
    DecisionSummaryResponse,
    RecommendationSummaryDTO,
    TradeOffSummaryDTO,
    EvidenceSummaryDTO,
    OperationalImpactDTO,
    DispatcherActionDTO,
    DecisionReadiness
)


# Agent display names for Evidence Panel
_AGENT_DISPLAY_NAMES = {
    "weather_agent": "Weather Intelligence",
    "contrail_agent": "Contrail Intelligence",
    "fuel_optimization_agent": "Fuel Optimization",
    "safety_agent": "Safety Validation",
    "explainability_agent": "Gemini Explainability",
}

_DISPATCHER_ACTIONS = [
    DispatcherActionDTO(
        action=DecisionEnum.APPROVE,
        label="Approve Recommendation",
        description="Accept the AI-recommended altitude change and dispatch the instruction.",
    ),
    DispatcherActionDTO(
        action=DecisionEnum.REJECT,
        label="Reject Recommendation",
        description="Reject the recommendation. The current flight plan remains unchanged.",
    ),
    DispatcherActionDTO(
        action=DecisionEnum.REQUEST_SCENARIO,
        label="Request Alternative",
        description="Request the AI to generate an alternative scenario for further review.",
    ),
]


def map_mission_to_decision_summary(state: MissionState) -> DecisionSummaryResponse:
    """
    Pure mapping layer. Converts MissionState into DecisionSummaryResponse.
    No business logic. No LangGraph execution.
    """
    mission = state.mission
    rec = state.recommendation
    tradeoff = state.tradeoff
    impact = state.impact
    explainability = state.explainability

    # --- Recommendation DTO ---
    selected_option = next(
        (o for o in rec.options if o.label == rec.recommended_option),
        rec.options[0] if rec.options else None,
    )
    recommendation_dto = RecommendationSummaryDTO(
        title=f"Climb to FL{selected_option.altitude_ft // 100}" if selected_option else rec.recommended_option,
        recommended_action=rec.recommended_option,
        confidence=rec.confidence,
        reasoning_summary=rec.reasoning_summary,
        recommendation_status="PENDING_REVIEW",
        version="v3",
        generated_at=state.timestamp,
        workflow_version=state.orchestrator.workflow_version if state.orchestrator else "1.0",
    )

    # --- Decision Readiness ---
    failed_agents = [a for a in state.agents if a.status.value == "FAILED"]
    if failed_agents:
        readiness = DecisionReadiness(
            status="BLOCKED",
            summary="Safety validation failed." if any(a.agent_name == "safety_agent" for a in failed_agents) else "Validation agents failed.",
            blocking_reasons=[f"{a.agent_name} failed" for a in failed_agents]
        )
    elif rec.confidence < 0.8:
        readiness = DecisionReadiness(
            status="REVIEW_REQUIRED",
            summary="Fuel optimization confidence below threshold.",
            blocking_reasons=["Low confidence recommendation"]
        )
    else:
        readiness = DecisionReadiness(
            status="READY",
            summary="All validation agents completed successfully.",
            blocking_reasons=[]
        )

    # --- Trade-off DTO ---
    altitude_change = (tradeoff.recommended_altitude_ft - tradeoff.current_altitude_ft) if tradeoff else 0
    tradeoffs_dto = TradeOffSummaryDTO(
        current_altitude_ft=tradeoff.current_altitude_ft if tradeoff else 0,
        recommended_altitude_ft=tradeoff.recommended_altitude_ft if tradeoff else 0,
        fuel_delta_pct=tradeoff.fuel_delta_pct if tradeoff else 0.0,
        co2e_delta_kg=-(impact.co2e_reduction_kg) if impact else 0.0,
        contrail_reduction_pct=selected_option.co2e_reduction_kg if selected_option else 0.0,
        altitude_change_ft=altitude_change,
        schedule_impact_minutes=tradeoff.recommended_flight_time_min - tradeoff.current_flight_time_min if tradeoff else 0,
        current_contrail_risk=tradeoff.current_contrail_risk if tradeoff else mission.contrail_risk,
        recommended_contrail_risk=tradeoff.recommended_contrail_risk if tradeoff else mission.contrail_risk,
    )

    # --- Evidence DTO ---
    evidence_list: list[EvidenceSummaryDTO] = []
    if explainability and explainability.evidence:
        for ev in explainability.evidence:
            evidence_list.append(EvidenceSummaryDTO(
                source=ev.source,
                status="Verified" if ev.confidence >= 0.80 else ("Warning" if ev.confidence >= 0.60 else "Low Confidence"),
                confidence=ev.confidence,
                summary=ev.finding,
                impact=ev.impact,
                last_updated=state.timestamp,
            ))

    # Supplement with agent-level evidence (agents that completed successfully)
    agent_sources = {ev.source for ev in evidence_list}
    for agent in state.agents:
        display = _AGENT_DISPLAY_NAMES.get(agent.agent_name, agent.agent_name)
        if display not in agent_sources and agent.status.value == "COMPLETED":
            evidence_list.append(EvidenceSummaryDTO(
                source=display,
                status="Verified",
                confidence=agent.confidence or 0.9,
                summary=agent.summary or f"{display} completed successfully.",
                impact="MEDIUM",
                last_updated=agent.finished_at or state.timestamp,
            ))

    # --- Operational Impact DTO ---
    impact_dto = OperationalImpactDTO(
        passengers=impact.passenger_impact if impact else "No impact",
        schedule=f"{'No change' if not impact or impact.schedule_impact_min == 0 else f'+{impact.schedule_impact_min} min'}",
        fuel=f"{'+' if tradeoffs_dto.fuel_delta_pct > 0 else ''}{tradeoffs_dto.fuel_delta_pct:.1f}%",
        crew="No action required",
        safety=impact.safety_assessment if impact else "Not assessed",
    )

    return DecisionSummaryResponse(
        mission_id=mission.mission_id,
        flight_number=mission.flight_number,
        origin=mission.origin,
        destination=mission.destination,
        aircraft_model=mission.aircraft_model,
        status=mission.status.value,
        readiness=readiness,
        recommendation=recommendation_dto,
        tradeoffs=tradeoffs_dto,
        evidence=evidence_list,
        operational_impact=impact_dto,
        confidence=rec.confidence,
        dispatcher_actions=_DISPATCHER_ACTIONS,
    )
