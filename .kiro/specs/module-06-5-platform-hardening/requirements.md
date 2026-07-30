# Requirements Document

## Introduction

Module 06.5 is a focused production-hardening sprint for the Green Vector Mission Control platform. It addresses four architectural issues identified during the Principal Architecture Review that must be resolved before Module 07 (Real Data Integration) begins. This module introduces no new features and makes no changes to existing API contracts, MissionState, or ADR decisions. It improves reliability, type safety, and frontend correctness within the existing architecture.

The four work items are:
1. **HTTP Error Handling** — Centralized, structured error responses across all 12 API endpoints
2. **Frontend Decision Submission** — Replace the `setTimeout` simulation in `decision.store.ts` with real backend API calls via the existing `useSubmitDecision` TanStack Query mutation
3. **Typed Audit Decisions** — Replace `AuditMetadata.decisions: list[dict]` with a strongly typed `DecisionAuditEntry` model without changing any JSON wire format
4. **Timeline Dispatcher Decision** — Populate `TimelineSummary.dispatcher_decision` (currently always `None`) from `DecisionRepository.get_latest_decision()`

---

## Glossary

- **API**: The FastAPI backend application running at `apps/api/`, exposed under `/api/v1/`
- **Decision_Center**: The React frontend component (`DecisionConsole.tsx`) through which a dispatcher submits APPROVE / REJECT / REQUEST_SCENARIO decisions
- **Decision_Store**: The Zustand store `decision.store.ts` that manages UI state for the Decision Center
- **DecisionAuditEntry**: The new strongly-typed Pydantic model that replaces `dict` inside `AuditMetadata.decisions`
- **DecisionRepository**: The append-only SQLAlchemy repository (`decision_repository.py`) that owns all reads and writes of `DispatcherDecisionRecord`
- **Error_Handler**: The centralized FastAPI exception handler registered in `main.py`
- **ErrorResponse**: The standard Pydantic error response model returned by all API error paths
- **MissionProvider**: The `DatabaseMissionProvider` singleton (`mission_provider.py`) that is the sole access point for `MissionState`
- **MissionState**: The locked top-level API contract defined in `domain.py`; must not change shape
- **Router**: A FastAPI `APIRouter` — currently `missions.py`; must remain thin with no business logic
- **Service**: A service-layer module (e.g., `timeline_service.py`, `governance` package) that contains business logic; called by Routers, never calls Routers
- **TimelineService**: `timeline_service.py` — builds `ExecutionTimelineResponse` from `MissionState`
- **TimelineSummary**: The `TimelineSummary` Pydantic model in `timeline.py`; `dispatcher_decision` field is currently always `None`
- **TanStack_Query**: The React Query library (`@tanstack/react-query`) already used for data fetching and mutation in the frontend
- **useSubmitDecision**: The existing TanStack Query mutation hook in `mission.service.ts` that calls `POST /{missionId}/decision`

---

## Requirements

### Requirement 1: Centralized HTTP Error Handling

**User Story:** As a frontend developer, I want every API endpoint to return a structured JSON error response so that the frontend can display meaningful error messages instead of HTML stack traces.

#### Acceptance Criteria

1. THE API SHALL define a single `ErrorResponse` Pydantic model with fields: `error` (string), `detail` (string), and `status_code` (integer).
2. THE Error_Handler SHALL be registered as a global exception handler in `main.py` and SHALL intercept all unhandled exceptions before they reach the ASGI framework.
3. WHEN an unhandled Python exception reaches the Error_Handler, THE Error_Handler SHALL return an `ErrorResponse` with `status_code` 500 and a generic `detail` value that does not include the internal exception message or Python traceback.
4. WHEN a `fastapi.HTTPException` is raised anywhere in the Router or Service layers, THE API SHALL return an `ErrorResponse` serialised as JSON with the matching HTTP status code.
5. WHEN a requested mission does not exist in the database, THE Service SHALL raise an `HTTPException` with `status_code` 404.
6. WHEN a dispatcher submits a decision for a mission that is in an invalid state for that decision type, THE Service SHALL raise an `HTTPException` with `status_code` 409.
7. WHEN an external dependency (LLM or database) is unavailable during a request, THE Service SHALL raise an `HTTPException` with `status_code` 503.
8. WHEN an incoming request body fails Pydantic validation, THE API SHALL return an `ErrorResponse` with `status_code` 400.
9. THE Error_Handler SHALL log every error response using the existing structured JSON logger with fields: `status_code`, `error`, `mission_id` (where available), and `execution_id` (where available).
10. THE Router SHALL remain thin: router functions SHALL NOT contain business logic beyond translating a caught service exception into an `HTTPException`, and all primary business logic SHALL reside in the Service layer.
11. THE Service SHALL remain the owner of all business logic; Services may raise `HTTPException` directly to signal operational errors.

---

### Requirement 2: Frontend Decision Submission

**User Story:** As a flight dispatcher, I want my APPROVE, REJECT, or REQUEST_SCENARIO decision to be persisted to the backend so that the mission audit trail is immediately updated in the timeline, governance, and decision views.

#### Acceptance Criteria

1. WHEN a dispatcher clicks APPROVE, REJECT, or REQUEST_SCENARIO in the Decision_Center, THE Decision_Store SHALL call `useSubmitDecision` to POST the decision to `POST /api/v1/missions/{missionId}/decision` instead of using `setTimeout`.
2. THE Decision_Store SHALL read the `missionId` required by `useSubmitDecision` from the current mission context so that the correct mission receives the decision.
3. WHILE the API call is in-flight, THE Decision_Center SHALL display a loading state on the active button and disable all decision buttons to prevent duplicate submissions.
4. WHEN the API call returns a successful `DecisionResponse`, THE Decision_Center SHALL display a success confirmation message that includes the `audit_id` from the response.
5. WHEN the API call returns a successful `DecisionResponse`, THE Decision_Store SHALL invalidate the following TanStack_Query query keys so that stale data is refetched:
   - `['mission', missionId]`
   - `['timeline', missionId]`
   - `['governance', missionId]`
   - `['decisions', missionId]`
6. WHEN the API call returns an error response, THE Decision_Center SHALL display an error notification with the `detail` field from the `ErrorResponse` body.
7. THE Decision_Store `submitDecision` function SHALL accept the dispatcher's `notes`, `reviewer` identity, and selected `action` as part of the `DispatcherDecision` payload sent to the backend.
8. THE Decision_Store SHALL NOT change the shape of `DispatcherDecision`; the payload field names (`decision`, `notes`, `reviewer`, `timestamp`) SHALL remain identical to the existing backend contract.
9. WHEN the dispatcher clicks the reset action, THE Decision_Store SHALL clear `selectedAction`, `notes`, and `confirmationVisible` state, and SHALL cancel any in-flight mutation.
10. THE Decision_Center SHALL NOT change any existing prop interfaces or component boundaries visible to parent components.

---

### Requirement 3: Typed Audit Decisions

**User Story:** As a backend developer, I want `AuditMetadata.decisions` to be strongly typed so that the Python type checker can verify all audit entry access at compile time without any change to the JSON wire format.

#### Acceptance Criteria

1. THE API SHALL introduce a new Pydantic model `DecisionAuditEntry` in `domain.py` with the following fields: `decision` (DecisionEnum), `notes` (str), `reviewer` (str), `timestamp` (datetime), `audit_id` (str), and `override_reason` (Optional[str]).
2. THE `AuditMetadata` model SHALL change its `decisions` field type from `list[dict]` to `list[DecisionAuditEntry]`.
3. WHEN `AuditMetadata` is serialised to JSON (e.g., via `model_dump_json()`), THE serialised output SHALL be byte-for-byte equivalent to the previous `list[dict]` serialisation for the same logical data, preserving the existing wire format; the `DecisionAuditEntry` model SHALL be configured so that all fields — including enum fields such as `decision` — serialise to the same primitive types (e.g., string, not enum object representation) as the previous `dict` values.
4. THE mission_orchestrator `submit_dispatcher_decision` function SHALL construct a `DecisionAuditEntry` object (not a plain `dict`) when appending a new decision to `AuditMetadata.decisions`.
5. THE timeline_mapper `map_state_to_timeline` function SHALL access `DecisionAuditEntry` fields via typed attribute access (e.g., `latest.decision`) rather than `dict.get()` calls, and SHALL no longer require the `isinstance(latest, dict)` branch.
6. THE governance_mapper functions that iterate over `AuditMetadata.decisions` SHALL access fields via typed attributes without defensive `dict.get()` calls.
7. WHEN `MissionState` is deserialised from the database JSON blob by `MissionRepository`, the `AuditMetadata.decisions` list SHALL deserialise correctly into `list[DecisionAuditEntry]` instances.
8. THE API response for `GET /api/v1/missions/{id}` SHALL return identical JSON to its pre-Module-06.5 response for all existing test fixtures; no client-visible field names or types SHALL change.
9. THE `DecisionAuditEntry` model SHALL be compatible with `model_copy()` and `model_dump()` usage patterns present in `mission_orchestrator.py`.

---

### Requirement 4: Timeline Dispatcher Decision

**User Story:** As a flight dispatcher, I want the timeline summary to show the latest dispatcher decision so that I can see at a glance whether a mission has been approved, rejected, or sent back for scenario review.

#### Acceptance Criteria

1. WHEN `get_mission_timeline` is called for a mission that has at least one persisted decision, THE TimelineService SHALL populate `TimelineSummary.dispatcher_decision` with the `decision` value of the latest `DispatcherDecisionRecord` returned by `DecisionRepository.get_latest_decision()`.
2. WHEN `get_mission_timeline` is called for a mission that has no persisted decisions, THE TimelineService SHALL set `TimelineSummary.dispatcher_decision` to `None`.
3. THE TimelineService SHALL retrieve the latest decision by injecting a `DecisionRepository` instance constructed from a new `AsyncSession`; THE TimelineService SHALL NOT read decisions from `MissionState.audit.decisions` for the purpose of populating the summary field.
4. THE TimelineService SHALL NOT introduce any new SQL queries beyond calling `DecisionRepository.get_latest_decision()`; no direct SQLAlchemy statement construction SHALL appear in `timeline_service.py`.
5. THE `TimelineSummary.dispatcher_decision` field, when populated, SHALL contain a string value equal to the `decision` column of the latest `DispatcherDecisionRecord` (e.g., `"APPROVE"`, `"REJECT"`, `"REQUEST_SCENARIO"`).
6. THE `ExecutionTimelineResponse` model and `TimelineSummary` model shapes SHALL NOT change; `dispatcher_decision` SHALL remain `Optional[str]`.
7. THE `get_mission_timeline` function signature SHALL NOT change; all callers (the Router and existing tests) SHALL require no modification.
8. WHEN `DecisionRepository.get_latest_decision()` raises an exception (e.g., database unavailable), THE TimelineService SHALL log the error and return `TimelineSummary.dispatcher_decision` as `None` rather than allowing the exception to propagate and fail the entire timeline response.

---

### Requirement 5: Preservation of Existing Contracts and Architecture

**User Story:** As a principal architect, I want all 75 existing tests to continue passing and all architectural layer rules to be enforced so that Module 07 starts from a verified, stable foundation.

#### Acceptance Criteria

1. THE API SHALL preserve all existing endpoint paths, HTTP methods, request body schemas, and response body schemas defined in `missions.py` without modification.
2. THE MissionState contract (all fields of `MissionState` and its nested models, excluding `AuditMetadata.decisions` type annotation) SHALL NOT change.
3. THE Router SHALL delegate all logic to Services and SHALL NOT access repositories directly or contain database imports.
4. THE Service layer SHALL NOT import from `app.api.routers` or contain routing logic.
5. THE MissionProvider SHALL remain the sole access point for `MissionState`; no Service or Router SHALL call `run_mission_orchestration()` directly.
6. THE Mapper functions SHALL remain pure: no database access, no side effects, no HTTP calls.
7. WHEN the Module 06.5 changes are applied, all 75 pre-existing tests SHALL pass without modification to test logic or fixtures.
8. THE API SHALL NOT introduce SQL statements or SQLAlchemy query construction outside of Repository classes.
9. THE ADR decisions (ADR-001 through ADR-008) SHALL NOT be violated by any change introduced in Module 06.5.
