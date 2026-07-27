# ADR-006: Mission Replay Engine Architecture

## Status
Accepted

## Context
Flight Dispatchers and Operations Managers need the ability to step through the AI reasoning process after a mission is completed. This requires a view that visualises the chronological execution history without re-triggering any AI computation.

Two options were considered:

1. **Re-invoke LangGraph** on demand to simulate execution.
2. **Project from immutable Timeline events** generated in Module 04A.

## Decision
We chose Option 2. The Replay Engine is a **read-only, frontend-driven visualisation** of the immutable `ExecutionTimelineResponse` captured during the original workflow run.

Key constraints:
- `ReplayService` calls `TimelineService`; it never invokes LangGraph.
- `ReplayMapper` converts `TimelineEvent` objects into `ReplayFrame` objects.
- `ReplaySnapshot` is a **lightweight projection** — it never exposes the full `MissionState`.
- `ReplayFrame` contains an explicit `snapshot` (domain state) and `details` (debug metadata) separation.
- Replay playback state (`isPlaying`, `currentFrameIndex`, `playbackSpeed`) lives entirely in the Zustand `replay.store.ts`.
- **Replay always starts paused.** Playback begins only when the user explicitly presses Play.

## Consequences

### Positive
- No risk of unintended AI execution during replay.
- Replay is deterministic and reproducible — same frames every time.
- `ReplayFrame` schema is decoupled from `MissionState`, so the workflow can evolve without breaking replay clients.
- Lightweight snapshots prevent payload bloat as `MissionState` grows over time.

### Negative
- Replay reflects the original execution only — does not reflect live changes to agent logic.
- Replay data is only as rich as the Timeline events captured during execution.

## Data Flow

```
MissionState
    ↓ (LangGraph execution - Module 02)
TimelineMapper
    ↓
ExecutionTimelineResponse (Module 04A)
    ↓
ReplayMapper
    ↓
ReplayFrame [ snapshot: ReplaySnapshot, details: ReplayFrameDetails ]
    ↓
GET /api/v1/missions/{id}/replay
    ↓
ReplayPanel (Frontend)
    ↓
replay.store.ts (Playback State)
```

## Future Compatibility
`ReplayFrame` is an immutable projection of Timeline events and is intentionally independent from `MissionState` to allow the workflow schema to evolve without breaking replay clients. Future Audit Trail and Executive Analytics modules can reuse `ReplayFrame` contracts without modification.
