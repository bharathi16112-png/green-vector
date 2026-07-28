from app.services.replay.replay_mapper import map_timeline_to_replay
from app.schemas.responses.timeline import ExecutionTimelineResponse, TimelineSummary
from app.services.timeline.timeline_mapper import map_state_to_timeline

def test_frame_count_equals_event_count(mock_state):
    events = map_state_to_timeline(mock_state)
    timeline = ExecutionTimelineResponse(
        mission_id=mock_state.mission_id,
        execution_id="exec-123",
        summary=TimelineSummary(
            workflow_version="2.0",
            execution_time_ms=2000,
            total_agents=2,
            successful_agents=2,
            failed_agents=0,
            llm_calls=0
        ),
        events=events
    )
    frames = map_timeline_to_replay(timeline)
    assert len(frames) == len(timeline.events)

def test_frames_contain_snapshot(mock_state):
    events = map_state_to_timeline(mock_state)
    timeline = ExecutionTimelineResponse(
        mission_id=mock_state.mission_id,
        execution_id="exec-123",
        summary=TimelineSummary(
            workflow_version="2.0",
            execution_time_ms=2000,
            total_agents=2,
            successful_agents=2,
            failed_agents=0,
            llm_calls=0
        ),
        events=events
    )
    frames = map_timeline_to_replay(timeline)
    for frame in frames:
        assert frame.snapshot is not None
