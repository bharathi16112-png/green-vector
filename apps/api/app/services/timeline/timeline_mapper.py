import uuid
from app.schemas.domain import MissionState, AgentStatusEnum
from app.schemas.responses.timeline import TimelineEvent, TimelineEventType, TimelineEventMetadata

def map_state_to_timeline(state: MissionState) -> list[TimelineEvent]:
    """
    Timeline events are append-only.
    Existing events must never be edited.
    Future Replay and Audit depend on immutable ordering.
    """
    events: list[TimelineEvent] = []
    seq = 1

    # 1. Mission Created
    events.append(TimelineEvent(
        id=f"evt-{uuid.uuid4().hex[:8]}",
        sequence=seq,
        timestamp=state.audit.last_updated if state.audit else state.execution_context.start_time,
        event_type=TimelineEventType.MISSION_CREATED,
        title="Mission Created",
        summary=f"Mission {state.mission.flight_number if state.mission else 'Unknown'} initialized.",
        status=AgentStatusEnum.COMPLETED,
        metadata=TimelineEventMetadata(execution_id=state.orchestrator.execution_id)
    ))
    seq += 1

    # 2. Agent Executions
    for agent in state.agents:
        is_llm = agent.agent_name == "Explainability Engine"
        
        evt_type = TimelineEventType.LLM_COMPLETED if is_llm else TimelineEventType.AGENT_COMPLETED
        # We don't have start/end separation in the current state representation (just a single record per agent),
        # so we model it as a completed event with duration.
        
        metadata = TimelineEventMetadata(
            confidence=agent.confidence,
            llm_metadata=agent.llm_metadata
        )
        
        # If it's explainability, we can attach evidence
        if is_llm and state.explainability:
            metadata.evidence = state.explainability.evidence

        events.append(TimelineEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            sequence=seq,
            timestamp=agent.finished_at or state.orchestrator.completed_at or state.orchestrator.started_at,
            event_type=evt_type,
            title=f"{agent.agent_name} Execution",
            summary=agent.summary or f"Executed {agent.agent_name}",
            agent_name=agent.agent_name,
            status=agent.status,
            duration_ms=agent.duration_ms,
            metadata=metadata
        ))
        seq += 1

    # 3. Dispatcher Decision (if any)
    if state.audit and state.audit.decisions:
        latest_decision = state.audit.decisions[-1]
        events.append(TimelineEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            sequence=seq,
            timestamp=latest_decision.timestamp,
            event_type=TimelineEventType.DISPATCHER_DECISION,
            title="Dispatcher Decision",
            summary=f"Action: {latest_decision.action}",
            status=AgentStatusEnum.COMPLETED,
            metadata=TimelineEventMetadata(
                decision_action=latest_decision.action,
                reasoning=latest_decision.reasoning
            )
        ))
        seq += 1
        
        # 4. Mission Completed (if dispatched)
        events.append(TimelineEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            sequence=seq,
            timestamp=state.decision.timestamp,
            event_type=TimelineEventType.MISSION_COMPLETED,
            title="Mission Completed",
            summary="Workflow finalized.",
            status=AgentStatusEnum.COMPLETED,
            metadata=TimelineEventMetadata()
        ))
        seq += 1

    return events
