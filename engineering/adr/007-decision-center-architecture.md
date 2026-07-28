# ADR 007: Decision Center Architecture

## Status
Accepted

## Context
Green Vector's Module 05 required transforming the Mission Workspace into a Decision Cockpit, moving away from a simple "Recommendation" view to a robust "Decision Center" that dispatchers can rely on to make informed and accountable operational decisions. The challenge was ensuring that the frontend presentation logic remained decoupled from the backend orchestration logic, while surfacing comprehensive AI validation (Evidence, Trade-offs, Operational Impacts, and Readiness).

## Decision
We decided to adopt a **Backend Projection (Mapper) Architecture**:
1. **Single Source of Truth**: The `MissionState` object (defined in `domain.py`) remains the single underlying contract across the entire LangGraph workflow.
2. **Pure Projection Layer**: A `DecisionMapper` (`decision_mapper.py`) was introduced to map the rich `MissionState` into a stable, presentation-friendly `DecisionSummaryResponse` DTO. This mapper computes synthetic statuses (e.g., `DecisionReadiness`) dynamically, ensuring no duplication of business logic or AI computation state.
3. **Dedicated Presentation Contracts**: We formalized new DTOs (e.g., `RecommendationSummaryDTO`, `TradeOffSummaryDTO`, `EvidenceSummaryDTO`) containing metadata like `version`, `generated_at`, and `workflow_version` to provide an accountable audit trail on the frontend.
4. **Zustand State Management**: The frontend relies on a `Zustand` store to manage dispatcher intent (`APPROVE`, `REJECT`, `REQUEST_SCENARIO`), keeping UI interaction state local to the feature until final submission (simulated for now, persistent in Module 06).
5. **Default Landing View**: The Decision Center is now the primary, default view for the Mission Workspace, reflecting its role as the operational core of the product.

## Consequences
- **Positive**: 
  - Complete decoupling between AI orchestration (LangGraph) and frontend rendering.
  - The API contract for the frontend is much more stable; changes to the internal LangGraph state won't break the UI as long as the mapper is updated.
  - Dispatchers receive clear, actionable data with explicit readiness states (`READY`, `REVIEW_REQUIRED`, `BLOCKED`).
- **Negative**:
  - Introduces an additional mapping step that requires maintenance whenever new AI nodes output data meant for the dispatcher.
