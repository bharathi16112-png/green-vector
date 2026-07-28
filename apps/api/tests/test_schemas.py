from app.schemas.responses.decision import DecisionSummaryResponse
from app.schemas.domain import MissionState, DecisionEnum
from app.services.decision.decision_mapper import map_mission_to_decision_summary

def test_decision_summary_response_serializes(mock_state):
    summary = map_mission_to_decision_summary(mock_state)
    dumped = summary.model_dump()
    assert dumped["mission_id"] == mock_state.mission_id

    # ensure it round trips
    restored = DecisionSummaryResponse.model_validate(dumped)
    assert restored.mission_id == mock_state.mission_id

def test_mission_state_is_valid_with_defaults():
    # Only mission_id is strictly required by the base model GraphState
    state = MissionState(mission_id="m-test-defaults")
    assert state.mission_id == "m-test-defaults"
    assert state.mock_mode is True

def test_dispatcher_decision_enum_values():
    values = [e.value for e in DecisionEnum]
    assert "APPROVE" in values
    assert "REJECT" in values
    assert "REQUEST_SCENARIO" in values
