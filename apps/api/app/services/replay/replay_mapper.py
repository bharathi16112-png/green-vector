from typing import List
from app.schemas.responses.timeline import ExecutionTimelineResponse, TimelineEventType
from app.schemas.responses.replay import ReplayFrame, ReplaySnapshot, ReplayFrameDetails, ReplayMissionResponse


def map_timeline_to_replay(timeline: ExecutionTimelineResponse) -> List[ReplayFrame]:
    """
    Convert an immutable ExecutionTimelineResponse into ordered ReplayFrames.
    
    - No business logic.
    - No LangGraph execution.
    - Produces a lightweight ReplaySnapshot at each step (never the full MissionState).
    - ReplayFrame is an immutable projection of Timeline events and is intentionally
      independent from MissionState to allow the workflow schema to evolve without 
      breaking replay clients.
    """
    frames: List[ReplayFrame] = []
    accumulated_ms = 0

    # Build a running lightweight snapshot state - never expose raw MissionState
    snapshot_state = ReplaySnapshot()

    for event in timeline.events:
        dur = event.duration_ms or 0
        accumulated_ms += dur

        # Incrementally update the synthetic snapshot as we step through events
        if event.event_type in (TimelineEventType.AGENT_STARTED, TimelineEventType.AGENT_COMPLETED):
            snapshot_state.current_agent = event.agent_name
            if event.metadata.confidence is not None:
                snapshot_state.confidence = event.metadata.confidence

        elif event.event_type in (TimelineEventType.LLM_STARTED, TimelineEventType.LLM_COMPLETED):
            snapshot_state.current_agent = "Explainability Engine"
            snapshot_state.recommendation_status = "Computed"

        elif event.event_type == TimelineEventType.DISPATCHER_DECISION:
            snapshot_state.dispatcher_decision = event.metadata.decision_action
            snapshot_state.recommendation_status = "Reviewed"

        elif event.event_type == TimelineEventType.MISSION_COMPLETED:
            snapshot_state.recommendation_status = "Final"

        # Build optional debug frame details
        details = ReplayFrameDetails(
            execution_id=event.metadata.execution_id,
            llm_metadata=event.metadata.llm_metadata.model_dump() if event.metadata.llm_metadata else None,
            agent_metadata={"agent_name": event.agent_name, "status": event.status} if event.agent_name else None,
            evidence=[e.model_dump() for e in event.metadata.evidence] if event.metadata.evidence else None,
        )

        frames.append(ReplayFrame(
            sequence=event.sequence,
            timestamp=event.timestamp,
            event_type=event.event_type,
            title=event.title,
            summary=event.summary,
            duration_ms=event.duration_ms,
            accumulated_duration_ms=accumulated_ms,
            snapshot=snapshot_state.model_copy(),
            details=details,
        ))

    return frames
