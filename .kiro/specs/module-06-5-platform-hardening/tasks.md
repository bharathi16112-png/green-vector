# Implementation Plan: Module 06.5 Platform Hardening

## Overview

This module implements four production-hardening improvements to the Green Vector Mission Control platform: centralized HTTP error handling, frontend decision submission via real API calls, strongly-typed audit decisions, and timeline dispatcher decision population. All changes preserve existing API contracts, maintain architectural layer separation, and ensure all 75 existing tests continue passing.

## Tasks

### 1. Centralized HTTP Error Handling

- [x] 1.1 Create ErrorResponse model and global exception handlers
  - Create `app/schemas/responses/error.py` with `ErrorResponse` Pydantic model (fields: `error`, `detail`, `status_code`)
  - Register global exception handler in `app/main.py` for catching all unhandled exceptions
  - Register HTTPException handler in `app/main.py` for FastAPI HTTPException
  - Implement structured logging with fields: `status_code`, `error`, `detail`, `request_path`, `request_method`, `mission_id` (when available)
  - Ensure 500 errors return generic message without exposing internal exception details
  - _Requirements: 1.1, 1.2, 1.3, 1.9_

- [x] 1.2 Update services to raise HTTPException for operational errors
  - Modify service methods to raise `HTTPException(status_code=404)` when mission not found
  - Modify service methods to raise `HTTPException(status_code=409)` when decision invalid for mission state
  - Modify service methods to raise `HTTPException(status_code=503)` when database or LLM unavailable
  - Ensure routers remain thin and only translate service exceptions to HTTP responses
  - _Requirements: 1.4, 1.5, 1.6, 1.7, 1.10, 1.11_

- [x] 1.3 Write integration tests for error handling
  - Test 404 NOT_FOUND: request non-existent mission returns correct ErrorResponse
  - Test 409 INVALID_STATE: submit decision for mission in DRAFT state
  - Test 503 SERVICE_UNAVAILABLE: simulate database unavailable
  - Test 500 INTERNAL_ERROR: simulate unhandled exception returns generic message
  - Test 400 VALIDATION_ERROR: invalid request body returns validation error
  - Verify all 12 existing endpoints return ErrorResponse format on failure
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8_

- [x]\* 1.4 Write unit tests for error handler logging
  - Test error handler includes all required structured logging fields
  - Test 500 errors sanitize internal exception messages
  - Test error handler formats ErrorResponse correctly for each status code
  - _Requirements: 1.9_

### 2. Frontend Decision Submission

- [x] 2.1 Update Decision Store to use TanStack Query mutation
  - Replace `setTimeout` in `submitDecision` function with call to `useSubmitDecision` mutation hook
  - Read `missionId` from mission context for API call
  - Set `isSubmitting: true` when mutation starts, `false` when complete
  - Display loading state and disable all decision buttons during in-flight API call
  - _Requirements: 2.1, 2.2, 2.3, 2.8_

- [ ] 2.2 Implement success and error handling for decision submission
  - On success: display confirmation message with `audit_id` from response
  - On success: invalidate query keys `['mission', missionId]`, `['timeline', missionId]`, `['governance', missionId]`, `['decisions', missionId]`
  - On error: display error notification with `detail` field from ErrorResponse
  - Pass `notes`, `reviewer`, and `action` in DispatcherDecision payload to backend
  - _Requirements: 2.4, 2.5, 2.6, 2.7_

- [ ] 2.3 Add reset action handler for decision center
  - Clear `selectedAction`, `notes`, and `confirmationVisible` state on reset
  - Cancel any in-flight mutation when reset is triggered
  - Preserve existing prop interfaces and component boundaries
  - _Requirements: 2.9, 2.10_

- [x]\* 2.4 Write unit tests for Decision Store mutation integration
  - Test `submitDecision` calls `useSubmitDecision` with correct payload
  - Test query keys are invalidated after successful submission
  - Test error notification displays ErrorResponse detail field
  - Test buttons are disabled during submission
  - _Requirements: 2.1, 2.2, 2.3, 2.5, 2.6_

- [ ]\* 2.5 Write integration tests for decision submission flow
  - Test submit APPROVE decision → API receives payload → confirmation shown
  - Test submit decision while API unavailable → error notification displayed
  - Test submit decision for non-existent mission → 404 error displayed
  - Test query invalidation triggers refetch of mission, timeline, governance, decisions
  - _Requirements: 2.1, 2.4, 2.5, 2.6_

### 3. Typed Audit Decisions

- [x] 3.1 Create DecisionAuditEntry model and update AuditMetadata
  - Create `DecisionAuditEntry` Pydantic model in `app/schemas/domain.py` with fields: `decision` (DecisionEnum), `notes`, `reviewer`, `timestamp`, `audit_id`, `override_reason`
  - Configure `DecisionAuditEntry` with `use_enum_values=True` to serialize enums as strings
  - Change `AuditMetadata.decisions` type from `list[dict]` to `list[DecisionAuditEntry]`
  - Verify serialization produces byte-for-byte identical JSON to previous `list[dict]` format
  - _Requirements: 3.1, 3.2, 3.3, 3.9_

- [x] 3.2 Update mission orchestrator to construct DecisionAuditEntry
  - Modify `submit_dispatcher_decision` in `mission_orchestrator.py` to create `DecisionAuditEntry` object instead of plain dict
  - Ensure `model_copy()` and `model_dump()` usage patterns remain compatible
  - _Requirements: 3.4, 3.9_

- [x] 3.3 Update mappers to use typed attribute access
  - Modify `timeline_mapper.py` to access fields via `latest.decision` instead of `latest.get("decision")`
  - Remove `isinstance(latest, dict)` defensive branches
  - Modify `governance_mapper` functions to access fields via typed attributes instead of `dict.get()`
  - _Requirements: 3.5, 3.6_

- [x]\* 3.4 Write unit tests for DecisionAuditEntry serialization
  - Test DecisionAuditEntry serializes identically to previous dict format
  - Test DecisionEnum serializes as string, not enum object
  - Test DecisionAuditEntry deserializes from existing database JSON
  - Test AuditMetadata.decisions accepts list[DecisionAuditEntry]
  - _Requirements: 3.1, 3.2, 3.3_

- [x]\* 3.5 Write integration tests for typed audit decisions
  - Test create mission with DecisionAuditEntry → save → retrieve → verify type
  - Test existing mission with list[dict] → retrieve → deserializes to list[DecisionAuditEntry]
  - Test GET /missions/{id} response JSON identical to pre-Module-06.5 fixture
  - _Requirements: 3.7, 3.8_

- [x]\* 3.6 Run type checking with Mypy and Pyright
  - Verify Mypy strict mode passes with no dict access errors
  - Verify Pyright passes with all field access type-checked
  - _Requirements: 3.1, 3.2, 3.5, 3.6_

### 4. Timeline Dispatcher Decision

- [x] 4.1 Update TimelineService to populate dispatcher_decision
  - Inject `DecisionRepository` instance in `get_mission_timeline` using `AsyncSession` dependency
  - Call `DecisionRepository.get_latest_decision(mission_id)` to retrieve latest decision
  - Populate `TimelineSummary.dispatcher_decision` with decision value when available
  - Set `TimelineSummary.dispatcher_decision` to `None` when no decisions exist
  - _Requirements: 4.1, 4.2, 4.3, 4.5_

- [x] 4.2 Add error handling for repository exceptions
  - Wrap `get_latest_decision()` call in try-except block
  - Log error with structured fields when repository call fails
  - Return `TimelineSummary.dispatcher_decision=None` on exception instead of propagating error
  - Ensure timeline response does not fail when decision retrieval fails
  - _Requirements: 4.8_

- [ ] 4.3 Update router to pass AsyncSession to TimelineService
  - Add `db: AsyncSession = Depends(get_async_session)` parameter to `get_timeline` router function
  - Pass `db` parameter to `timeline_service.get_mission_timeline(mission_id, db)`
  - Preserve existing function signature compatibility for existing callers
  - _Requirements: 4.7_

- [x]\* 4.4 Write unit tests for TimelineService decision population
  - Test TimelineService calls DecisionRepository.get_latest_decision()
  - Test dispatcher_decision populated when decision exists
  - Test dispatcher_decision=None when no decisions exist
  - Test repository exception handled gracefully (logs error, returns None)
  - _Requirements: 4.1, 4.2, 4.8_

- [x]\* 4.5 Write integration tests for timeline dispatcher decision
  - Test mission with no decisions → timeline dispatcher_decision is None
  - Test mission with one decision → timeline dispatcher_decision is decision value
  - Test mission with multiple decisions → timeline dispatcher_decision is latest decision
  - Test DecisionRepository unavailable → timeline returns with dispatcher_decision=None
  - _Requirements: 4.1, 4.2, 4.8_

### 5. Final Integration and Verification

- [ ] 5.1 Run all existing tests to verify backward compatibility
  - Run all 75 pre-existing tests without modification
  - Verify all tests pass (backend unit tests, frontend unit tests, integration tests)
  - Verify no breaking changes to API contracts
  - _Requirements: 5.1, 5.2, 5.7_

- [ ] 5.2 Verify architectural layer rules preserved
  - Verify routers delegate all logic to services and do not access repositories directly
  - Verify services do not import from `app.api.routers`
  - Verify MissionProvider remains sole access point for MissionState
  - Verify mapper functions remain pure (no database access, side effects, or HTTP calls)
  - Verify no SQL statements outside Repository classes
  - _Requirements: 5.3, 5.4, 5.5, 5.6, 5.8, 5.9_

- [ ] 5.3 Final checkpoint - Ensure all tests pass
  - Ensure all 75 existing tests pass without modification
  - Ensure all new tests pass
  - Run Mypy strict mode and Pyright type checking
  - Verify API contract backward compatibility with golden fixtures
  - Ask the user if questions arise

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability (e.g., _Requirements: 1.1, 1.2_)
- All changes preserve existing API contracts and MissionState schema
- Architectural layer separation (ADR-001 through ADR-008) must be maintained throughout
- Testing strategy focuses on integration tests and type checking rather than property-based tests
- No database schema migrations required; all changes use existing tables
- Frontend changes isolated to decision.store.ts and related service files

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "3.1"] },
    { "id": 1, "tasks": ["1.2", "3.2", "4.1"] },
    { "id": 2, "tasks": ["1.3", "1.4", "3.3", "4.2"] },
    { "id": 3, "tasks": ["2.1", "3.4", "3.5", "3.6", "4.3"] },
    { "id": 4, "tasks": ["2.2", "2.3", "4.4", "4.5"] },
    { "id": 5, "tasks": ["2.4", "2.5", "5.1"] },
    { "id": 6, "tasks": ["5.2"] }
  ]
}
```
