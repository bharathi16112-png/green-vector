from app.services.timeline.timeline_mapper import map_state_to_timeline
from app.schemas.responses.timeline import TimelineEventType
def test_event_count_matches_agent_count(mock_state):
    events = map_state_to_timeline(mock_state)
    # At least 2 events per agent (STARTED, COMPLETED) + MISSION_CREATED + ORCHESTRATION_COMPLETED (if present)
    agent_events = [e for e in events if e.agent_name is not None]
    assert len(agent_events) == len(mock_state.agents)

def test_events_are_chronologically_ordered(mock_state):
    events = map_state_to_timeline(mock_state)
    for i in range(1, len(events)):
        assert events[i].timestamp >= events[i-1].timestamp

def test_mission_created_is_first_event(mock_state):
    events = map_state_to_timeline(mock_state)
    assert events[0].event_type == TimelineEventType.MISSION_CREATED
