"""
Timeline Mapper — Module 06 (patched)

Bug fixes applied in Module 06:
    1. state.decision does not exist on MissionState — was AttributeError at runtime.
       Fix: MISSION_COMPLETED timestamp now uses state.orchestrator.completed_at.
    2. state.audit.decisions contains DispatcherDecision dicts.
       The dict keys from model_dump() are 'decision', 'notes', 'reviewer',
       'timestamp' — NOT 'action' / 'reasoning' as the original code assumed.
       Fix: canonical field names (decision, notes) used consistently.
    3. Chronological ordering guarantee: agent timestamps may be identical when
       mock_mode produces instant durations. Sequence number is the tie-breaker —
       do NOT re-sort by timestamp; the event list is authoritative (ADR-003).

Public contract: list[TimelineEvent] — unchanged.
"""

import uuid

from app.schemas.domain import AgentStatusEnum, MissionState
from app.schemas.responses.timeline import (
    TimelineEvent,
    TimelineEventMetadata,
    TimelineEventType,
)


def map_state_to_timeline(state: MissionState) -> list[TimelineEvent]:
    """
    Projects MissionState into an ordered, append-only list of TimelineEvents.

    Timeline events are append-only.
    Existing events must never be edited or re-ordered.
    Future Replay and Audit modules depend on immutable ordering (ADR-006).
    """
    events: list[TimelineEvent] = []
    seq = 1

    # ------------------------------------------------------------------
    # 1. Mission Created
    # ------------------------------------------------------------------
    mission_created_ts = (
        state.audit.last_updated
        if state.audit
        else state.execution_context.start_time
        if state.execution_context
        else state.timestamp
    )
    events.append(
        TimelineEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            sequence=seq,
            timestamp=mission_created_ts,
            event_type=TimelineEventType.MISSION_CREATED,
            title="Mission Created",
            summary=(
                f"Mission {state.mission.flight_number if state.mission else 'Unknown'} "
                f"initialised."
            ),
            status=AgentStatusEnum.COMPLETED,
            metadata=TimelineEventMetadata(
                execution_id=(
                    state.orchestrator.execution_id if state.orchestrator else None
                )
            ),
        )
    )
    seq += 1

    # ------------------------------------------------------------------
    # 2. Agent Executions
    # ------------------------------------------------------------------
    for agent in state.agents:
        is_llm = agent.agent_name == "Explainability Engine"
        evt_type = (
            TimelineEventType.LLM_COMPLETED
            if is_llm
            else TimelineEventType.AGENT_COMPLETED
        )

        metadata = TimelineEventMetadata(
            confidence=agent.confidence,
            llm_metadata=agent.llm_metadata,
        )

        if is_llm and state.explainability:
            metadata.evidence = state.explainability.evidence

        events.append(
            TimelineEvent(
                id=f"evt-{uuid.uuid4().hex[:8]}",
                sequence=seq,
                timestamp=(
                    agent.finished_at
                    or (state.orchestrator.completed_at if state.orchestrator else None)
                    or state.timestamp
                ),
                event_type=evt_type,
                title=f"{agent.agent_name} Execution",
                summary=agent.summary or f"Executed {agent.agent_name}",
                agent_name=agent.agent_name,
                status=agent.status,
                duration_ms=agent.duration_ms,
                metadata=metadata,
            )
        )
        seq += 1

    # ------------------------------------------------------------------
    # 3. Dispatcher Decision (if any persisted decisions exist)
    #
    # Fix: audit.decisions stores DispatcherDecision dicts via model_dump().
    # Canonical keys: 'decision' (not 'action'), 'notes' (not 'reasoning'),
    # 'reviewer', 'timestamp'.
    # We use .get() with fallbacks so partial/legacy dicts degrade gracefully.
    # ------------------------------------------------------------------
    if state.audit and state.audit.decisions:
        latest = state.audit.decisions[-1]

        # Support both dict (from model_dump) and object (from Pydantic model)
        if isinstance(latest, dict):
            decision_action = latest.get("decision") or latest.get("action", "UNKNOWN")
            decision_notes = latest.get("notes") or latest.get("reasoning", "")
            decision_ts = latest.get("timestamp", state.timestamp)
            reviewer = latest.get("reviewer", "Unknown Dispatcher")
        else:
            # DispatcherDecision Pydantic object
            decision_action = str(latest.decision)
            decision_notes = latest.notes
            decision_ts = latest.timestamp
            reviewer = latest.reviewer

        events.append(
            TimelineEvent(
                id=f"evt-{uuid.uuid4().hex[:8]}",
                sequence=seq,
                timestamp=decision_ts,
                event_type=TimelineEventType.DISPATCHER_DECISION,
                title="Dispatcher Decision",
                summary=f"Action: {decision_action} — {reviewer}",
                status=AgentStatusEnum.COMPLETED,
                metadata=TimelineEventMetadata(
                    decision_action=decision_action,
                    reasoning=decision_notes,
                ),
            )
        )
        seq += 1

        # ------------------------------------------------------------------
        # 4. Mission Completed (only when a decision has been recorded)
        #
        # Fix: was referencing nonexistent state.decision — caused AttributeError.
        # Correct source: state.orchestrator.completed_at (authoritative timestamp).
        # ------------------------------------------------------------------
        completed_ts = (
            state.orchestrator.completed_at
            if state.orchestrator
            else decision_ts
        )
        events.append(
            TimelineEvent(
                id=f"evt-{uuid.uuid4().hex[:8]}",
                sequence=seq,
                timestamp=completed_ts,
                event_type=TimelineEventType.MISSION_COMPLETED,
                title="Mission Completed",
                summary="Workflow finalised.",
                status=AgentStatusEnum.COMPLETED,
                metadata=TimelineEventMetadata(),
            )
        )
        seq += 1

    return events
