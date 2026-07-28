from app.services.decision.decision_mapper import map_mission_to_decision_summary
from app.schemas.domain import AgentStatusEnum

def test_maps_recommendation_correctly(mock_state):
    summary = map_mission_to_decision_summary(mock_state)
    assert summary.recommendation is not None
    assert summary.recommendation.title == "Climb to FL330"
    assert summary.recommendation.recommended_action == "opt-01"
    assert summary.recommendation.confidence == 0.85

def test_readiness_is_ready_on_all_agents_completed(mock_state):
    summary = map_mission_to_decision_summary(mock_state)
    assert summary.readiness.status == "READY"
    assert len(summary.readiness.blocking_reasons) == 0

def test_readiness_is_blocked_on_failed_safety_agent(mock_state):
    # Modify state to simulate a failed safety agent
    mock_state.agents[1].status = AgentStatusEnum.FAILED
    mock_state.agents[1].summary = "Safety constraint violated"
    
    summary = map_mission_to_decision_summary(mock_state)
    
    assert summary.readiness.status == "BLOCKED"
    # The mapper actually appends the agent name to blocking_reasons when an agent fails
    assert any("safety_agent" in reason for reason in summary.readiness.blocking_reasons)

def test_evidence_supplements_with_agent_evidence(mock_state):
    summary = map_mission_to_decision_summary(mock_state)
    # Explainability evidence (1) + Agent Evidence (2 completed agents) = 3
    assert len(summary.evidence) == 3
    sources = [e.source for e in summary.evidence]
    assert "Weather Model" in sources
    assert "Weather Intelligence" in sources
    assert "Safety Validation" in sources
