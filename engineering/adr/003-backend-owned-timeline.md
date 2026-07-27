# ADR-003: Backend-Owned Timeline Generation

## Status
Accepted

## Context
The Mission Workspace requires an Operational Intelligence Timeline to display the AI workflow execution steps. The timeline can either be inferred and built on the frontend, or mapped explicitly by the backend.

## Decision
We chose to generate and serve the timeline representation entirely from the backend via a dedicated `timeline_mapper` and `timeline_service`.

## Consequences
- **Pros:** The frontend remains a "dumb" representational layer. Execution order and logic reside entirely in the backend, preventing UI bugs when workflow steps change. It paves the way for a future Replay Engine and Audit Engine that rely on immutable execution logs.
- **Cons:** Increases backend surface area by requiring mapping DTOs, separating the domain model (`MissionState`) from the view model (`ExecutionTimelineResponse`).
