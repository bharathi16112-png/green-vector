# ADR-002: MissionState as the Canonical Workflow State

## Status
Accepted

## Context
Orchestrating multiple intelligence modules requires a way to share data. We could pass specific variables between nodes, or maintain a single global state object.

## Decision
We chose to use a monolithic Pydantic model (`MissionState`) as the canonical workflow state for the LangGraph orchestrator.

## Consequences
- **Pros:** Type safety across the entire pipeline. Easy serialization for the frontend UI. Simplifies LangGraph node signatures (each node takes `MissionState` and returns `MissionState`).
- **Cons:** State schema can become large and requires careful management to ensure fields are populated correctly before downstream consumption.
