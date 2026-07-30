# Design Document: Module 06.5 Platform Hardening

## Overview

Module 06.5 is a focused production-hardening sprint that addresses four architectural issues identified during the Principal Architecture Review. This module introduces no new features and makes no breaking changes to existing API contracts, MissionState, or ADR decisions. It improves reliability, type safety, and frontend correctness within the existing architecture established in Module 06.

**Scope:** Four targeted improvements:

1. **Centralized HTTP Error Handling** — Structured, consistent error responses across all 12 API endpoints
2. **Frontend Decision Submission** — Replace setTimeout simulation with real backend persistence via TanStack Query
3. **Typed Audit Decisions** — Eliminate `list[dict]` in favor of strongly-typed `DecisionAuditEntry` model
4. **Timeline Dispatcher Decision** — Populate `TimelineSummary.dispatcher_decision` from persisted database records

**Non-Scope:**
- No new API endpoints
- No changes to MissionState schema (except `AuditMetadata.decisions` type annotation)
- No changes to ADR decisions
- No frontend component restructuring
- No database schema migration (all changes use existing tables)

**Success Criteria:**
- All 75 existing tests continue passing
- All architectural layer rules preserved (ADR-001 through ADR-008)
- Zero breaking changes to API contracts or frontend interfaces
- Improved error handling observable in frontend error messages
- Decision submission flows through real persistence instead of setTimeout mock


## Architecture

### System Context

Green Vector Mission Control is a full-stack monorepo with:
- **Frontend**: React 19 + Vite + TypeScript + TanStack Query
- **Backend**: FastAPI + Python 3.12 + SQLAlchemy async
- **Database**: SQLite (dev) / Postgres (prod)
- **State Management**: Zustand (frontend), DatabaseMissionProvider (backend)

### Architectural Layers (ADR-001)

```
┌─────────────────────────────────────────────┐
│ Router Layer (missions.py)                  │
│ - Thin HTTP handlers                        │
│ - Request validation                        │
│ - Response serialization                    │
│ - HTTPException translation                 │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│ Service Layer                               │
│ - Business logic                            │
│ - Orchestration coordination                │
│ - Error handling (raises HTTPException)     │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│ Repository Layer                            │
│ - SQL operations                            │
│ - Database access                           │
│ - DecisionRepository, MissionRepository     │
└─────────────────────────────────────────────┘
```

**Module 06.5 Interaction Points:**

1. **Error Handler** → Intercepts all exceptions before ASGI framework
2. **Router** → Translates service exceptions to HTTP responses
3. **Service** → Raises HTTPException for operational errors
4. **Frontend Store** → Calls TanStack Query mutations instead of setTimeout
5. **Domain Models** → `AuditMetadata.decisions` changes from `list[dict]` to `list[DecisionAuditEntry]`


### Design Principles

1. **Zero Breaking Changes**: All existing API contracts, frontend interfaces, and test fixtures remain unchanged
2. **Layer Separation**: Routers stay thin, Services own business logic, Repositories own SQL
3. **Type Safety**: Eliminate runtime dict access in favor of compile-time checked models
4. **Fail-Fast**: Services raise HTTPException immediately on operational errors
5. **Defensive Resilience**: Error handler catches all unhandled exceptions with safe defaults
6. **Frontend Parity**: Decision Store matches backend contract exactly, no intermediate transformations

### Risk Mitigation

**Backward Compatibility:**
- `DecisionAuditEntry` serialization is byte-for-byte identical to previous `dict` format
- All field names in frontend `DispatcherDecision` unchanged
- Timeline mapper logic preserved (can still handle dict access during transition)

**Testing Strategy:**
- All 75 existing tests must pass without modification
- New tests for error handler, typed models, and decision submission
- Integration tests for timeline dispatcher decision population

**Rollback Plan:**
- Single atomic PR per work item enables targeted rollback
- No database migrations required (uses existing schema)
- Frontend changes isolated to decision.store.ts


## Components and Interfaces

### 1. Centralized HTTP Error Handling

#### ErrorResponse Model

**Location:** `app/schemas/responses/error.py` (new file)

```python
from pydantic import BaseModel

class ErrorResponse(BaseModel):
    """
    Standard error response returned by all API endpoints.
    Replaces HTML stack traces with structured JSON.
    """
    error: str           # High-level error category: "NOT_FOUND", "INVALID_STATE", etc.
    detail: str          # Human-readable message for frontend display
    status_code: int     # HTTP status code (400, 404, 409, 500, 503)
```

**Design Rationale:**
- Simple, flat structure (no nested objects) for easy frontend consumption
- `error` field enables programmatic client-side handling
- `detail` field provides user-facing message
- `status_code` redundant with HTTP status but included for client convenience

#### Global Exception Handler

**Location:** `app/main.py` (modified)

**Registration:**
```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.schemas.responses.error import ErrorResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catches all unhandled exceptions."""
    # Log with structured context
    # Return ErrorResponse with 500 status
    pass

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handles FastAPI HTTPException."""
    # Return ErrorResponse matching exc.status_code
    pass
```


**Error Logging Strategy:**

All errors logged with structured JSON fields:
- `status_code`: HTTP status code
- `error`: Error category string
- `detail`: Error message
- `mission_id`: When available from request path
- `execution_id`: When available from state
- `request_path`: Request URL path
- `request_method`: HTTP method
- `exception_type`: Python exception class name (for 500 errors)

**Error Response Matrix:**

| HTTP Status | Error Category | When Raised | Example Detail |
|-------------|----------------|-------------|----------------|
| 400 | VALIDATION_ERROR | Pydantic validation fails | "Invalid decision value: must be APPROVE, REJECT, or REQUEST_SCENARIO" |
| 404 | NOT_FOUND | Mission does not exist | "Mission m-999 not found" |
| 409 | INVALID_STATE | Decision invalid for mission state | "Cannot approve mission in DRAFT state" |
| 500 | INTERNAL_ERROR | Unhandled exception | "An unexpected error occurred. Please contact support." |
| 503 | SERVICE_UNAVAILABLE | External dependency down | "Database connection unavailable" |

**Security Considerations:**
- 500 errors NEVER expose internal exception messages or stack traces
- Generic "internal error" message returned to clients
- Full exception details logged server-side only
- Request correlation IDs enable log lookup without exposing internals


### 2. Frontend Decision Submission

#### Decision Store Integration

**Location:** `apps/web/src/features/decision-center/store/decision.store.ts` (modified)

**Current Implementation (setTimeout):**
```typescript
submitDecision: () => {
  set({ isSubmitting: true });
  setTimeout(() => {
    set({ isSubmitting: false, confirmationVisible: true });
  }, 800);
}
```

**New Implementation (TanStack Query):**
```typescript
submitDecision: (missionId: string, reviewer: string) => {
  set({ isSubmitting: true });
  // Call useSubmitDecision mutation hook
  // Handle success: set confirmationVisible, invalidate queries
  // Handle error: display error notification
}
```

#### TanStack Query Mutation Hook

**Location:** `apps/web/src/services/mission.service.ts` (existing, may need modifications)

**Expected Hook Signature:**
```typescript
export const useSubmitDecision = () => {
  return useMutation({
    mutationFn: async ({ missionId, decision }: SubmitDecisionParams) => {
      return api.post(`/missions/${missionId}/decision`, decision);
    },
    onSuccess: (data, variables) => {
      // Invalidate mission-related query keys
      queryClient.invalidateQueries(['mission', variables.missionId]);
      queryClient.invalidateQueries(['timeline', variables.missionId]);
      // ... more invalidations
    }
  });
};
```


**Query Invalidation Strategy:**

After successful decision submission, invalidate:
- `['mission', missionId]` — Mission detail view
- `['timeline', missionId]` — Execution timeline
- `['governance', missionId]` — Governance summary
- `['decisions', missionId]` — Decision history

This ensures all views reflect the newly persisted decision without manual refresh.

**Loading State Management:**

```typescript
interface DecisionState {
  isSubmitting: boolean;        // Tracks mutation in-flight status
  confirmationVisible: boolean; // Shows success confirmation
  errorMessage: string | null;  // Holds error detail from ErrorResponse
}
```

**UI State Transitions:**

1. User clicks APPROVE → `selectedAction` set to "APPROVE"
2. User clicks Submit → `isSubmitting` set to true, buttons disabled
3. API call in-flight → Spinner shown on submit button
4. Success → `confirmationVisible` set to true, `isSubmitting` set to false
5. Error → `errorMessage` set to `response.detail`, `isSubmitting` set to false

**Error Display:**

Display `errorMessage` in a toast notification or inline alert:
- 404: "Mission not found. It may have been deleted."
- 409: "This mission cannot be approved in its current state."
- 503: "Backend service unavailable. Please try again."
- 500: "An unexpected error occurred. Please contact support."


### 3. Typed Audit Decisions

#### DecisionAuditEntry Model

**Location:** `app/schemas/domain.py` (modified)

**New Model:**
```python
class DecisionAuditEntry(BaseModel):
    """
    Strongly-typed decision entry for audit trail.
    Replaces dict in AuditMetadata.decisions.
    """
    decision: DecisionEnum         # APPROVE | REJECT | REQUEST_SCENARIO
    notes: str
    reviewer: str                  # Dispatcher identity
    timestamp: datetime
    audit_id: str                  # Unique decision identifier
    override_reason: Optional[str] = None
    
    class Config:
        # Ensure enum serializes as string, not enum object
        use_enum_values = True
```

**AuditMetadata Change:**
```python
class AuditMetadata(BaseModel):
    mission_id: str
    created_at: datetime
    last_updated: datetime
    decisions: list[DecisionAuditEntry] = Field(default_factory=list)  # Was list[dict]
```

**Serialization Compatibility:**

The critical requirement is that `DecisionAuditEntry` serializes identically to the previous `dict` format:

```python
# Previous dict format:
{
    "decision": "APPROVE",
    "notes": "Flight plan approved",
    "reviewer": "J. Davies",
    "timestamp": "2024-01-15T10:30:00Z",
    "audit_id": "AUD-12345678",
    "override_reason": null
}

# DecisionAuditEntry.model_dump() must produce identical JSON
```

**Migration Strategy:**

The `AuditMetadata.decisions` field changes from `list[dict]` to `list[DecisionAuditEntry]`, but Pydantic will handle deserialization automatically:

1. Existing database records with `list[dict]` in JSON blob will deserialize correctly
2. New records will be written as `list[DecisionAuditEntry]` but serialize identically
3. No database migration required (schema unchanged)
4. Code accessing `.decisions` switches from dict access to attribute access

**Code Changes Required:**

1. **mission_orchestrator.py** — Change `append({"decision": ..., "notes": ...})` to `append(DecisionAuditEntry(...))`
2. **timeline_mapper.py** — Change `latest.get("decision")` to `latest.decision`
3. **governance_mapper.py** — Change `d.get("reviewer")` to `d.reviewer`

**Type Safety Benefits:**

- Mypy/Pyright catch incorrect field access at compile time
- IDE autocomplete for decision entry fields
- Refactoring tools can safely rename fields
- No runtime KeyError from missing dict keys


### 4. Timeline Dispatcher Decision

#### TimelineService Integration

**Location:** `app/services/timeline_service.py` (modified)

**Current Implementation:**
```python
async def get_mission_timeline(mission_id: str) -> ExecutionTimelineResponse:
    mission_state = await mission_provider.get_mission_state(mission_id)
    summary = TimelineSummary(
        mission_id=mission_state.mission_id,
        dispatcher_decision=None,  # Always None
        # ... other fields
    )
    return ExecutionTimelineResponse(summary=summary, ...)
```

**New Implementation:**
```python
async def get_mission_timeline(mission_id: str, db: AsyncSession) -> ExecutionTimelineResponse:
    mission_state = await mission_provider.get_mission_state(mission_id)
    
    # Retrieve latest decision from repository
    decision_repo = DecisionRepository(db)
    try:
        latest_decision = await decision_repo.get_latest_decision(mission_id)
        dispatcher_decision = latest_decision.decision if latest_decision else None
    except Exception as e:
        logger.error(f"Failed to retrieve latest decision for {mission_id}: {e}")
        dispatcher_decision = None  # Defensive: don't fail entire timeline response
    
    summary = TimelineSummary(
        mission_id=mission_state.mission_id,
        dispatcher_decision=dispatcher_decision,
        # ... other fields
    )
    return ExecutionTimelineResponse(summary=summary, ...)
```

**Design Rationale:**

- **Source of Truth**: DecisionRepository (database) is authoritative, not MissionState.audit.decisions
- **Error Resilience**: If repository call fails, timeline still returns with `dispatcher_decision=None`
- **No SQL in Service**: Service calls repository method; no direct SQLAlchemy queries
- **Session Management**: Router passes `AsyncSession` dependency to service

**DecisionRepository.get_latest_decision():**

**Location:** `app/repositories/decision_repository.py` (existing)

**Expected Signature:**
```python
class DecisionRepository:
    async def get_latest_decision(self, mission_id: str) -> Optional[DispatcherDecisionRecord]:
        """Returns most recent decision for mission, or None if no decisions exist."""
        result = await self.session.execute(
            select(DispatcherDecisionRecord)
            .where(DispatcherDecisionRecord.mission_id == mission_id)
            .order_by(DispatcherDecisionRecord.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
```

**Router Changes:**

**Location:** `app/api/routers/missions.py` (modified)

```python
@router.get("/{mission_id}/timeline", response_model=ExecutionTimelineResponse)
async def get_timeline(
    mission_id: str,
    db: AsyncSession = Depends(get_async_session)  # Add dependency
):
    return await timeline_service.get_mission_timeline(mission_id, db)
```

**Why Not Read from MissionState?**

MissionState.audit.decisions is a historical audit trail embedded in the state blob. The timeline summary needs the **latest persisted decision** from the append-only decision log. These may briefly diverge:

1. Dispatcher submits decision → written to `DispatcherDecisionRecord`
2. Next orchestration run → decision appended to MissionState.audit.decisions
3. Timeline should show decision immediately after step 1, not wait for step 2


## Data Models

### Core Domain Models

#### ErrorResponse

**Location:** `app/schemas/responses/error.py`

**Purpose:** Standard error response schema returned by all API endpoints

```python
class ErrorResponse(BaseModel):
    error: str           # Error category: "NOT_FOUND", "INVALID_STATE", etc.
    detail: str          # Human-readable message
    status_code: int     # HTTP status code
```

**Field Constraints:**
- `error`: Uppercase snake_case string (e.g., "VALIDATION_ERROR")
- `detail`: Max 500 characters
- `status_code`: Valid HTTP status code (400, 404, 409, 500, 503)

#### DecisionAuditEntry

**Location:** `app/schemas/domain.py`

**Purpose:** Strongly-typed decision entry for audit trail

```python
class DecisionAuditEntry(BaseModel):
    decision: DecisionEnum         # APPROVE | REJECT | REQUEST_SCENARIO
    notes: str
    reviewer: str                  # Dispatcher identity
    timestamp: datetime
    audit_id: str                  # Unique decision identifier
    override_reason: Optional[str] = None
    
    class Config:
        use_enum_values = True
```

**Field Constraints:**
- `decision`: Must be one of DecisionEnum values
- `notes`: Max 2000 characters
- `reviewer`: Max 100 characters
- `timestamp`: ISO 8601 datetime with timezone
- `audit_id`: Unique identifier (format: "AUD-{8 digits}")
- `override_reason`: Optional, max 500 characters


#### AuditMetadata (Modified)

**Location:** `app/schemas/domain.py`

**Purpose:** Mission audit trail metadata

```python
class AuditMetadata(BaseModel):
    mission_id: str
    created_at: datetime
    last_updated: datetime
    decisions: list[DecisionAuditEntry] = Field(default_factory=list)  # Changed from list[dict]
```

**Breaking Change Assessment:**
- **Type annotation only**: JSON wire format unchanged
- **Deserialization**: Pydantic automatically converts `list[dict]` to `list[DecisionAuditEntry]`
- **Serialization**: `use_enum_values=True` ensures enum serializes as string
- **Backward compatibility**: Existing database records deserialize correctly


#### TimelineSummary (Modified)

**Location:** `app/schemas/responses/timeline.py`

**Purpose:** High-level timeline summary for mission overview

```python
class TimelineSummary(BaseModel):
    mission_id: str
    dispatcher_decision: Optional[str] = None  # Populated from DecisionRepository
    # ... other fields unchanged
```

**Field Changes:**
- `dispatcher_decision`: Changes from always `None` to actual decision value when available


### Frontend Models

#### DispatcherDecision Payload

**Location:** `apps/web/src/types/mission.types.ts`

**Purpose:** Decision submission payload sent to backend

```typescript
interface DispatcherDecision {
  decision: 'APPROVE' | 'REJECT' | 'REQUEST_SCENARIO';
  notes: string;
  reviewer: string;
  timestamp: string; // ISO 8601
}
```

**Field Constraints:**
- `decision`: Must match backend DecisionEnum values exactly
- `notes`: Required, non-empty
- `reviewer`: Required, non-empty
- `timestamp`: ISO 8601 format (generated client-side)

**No Changes Required:** This interface already matches backend contract


#### DecisionResponse

**Location:** `apps/web/src/types/mission.types.ts`

**Purpose:** Response received after successful decision submission

```typescript
interface DecisionResponse {
  audit_id: string;
  mission_id: string;
  decision: string;
  created_at: string;
}
```

**Usage:** Display `audit_id` in success confirmation message


### Database Models

#### DispatcherDecisionRecord (Existing)

**Location:** `app/database/models.py`

**Purpose:** Append-only decision log table

```python
class DispatcherDecisionRecord(Base):
    __tablename__ = "dispatcher_decisions"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    audit_id: Mapped[str] = mapped_column(unique=True)
    mission_id: Mapped[str] = mapped_column(index=True)
    decision: Mapped[str]  # "APPROVE" | "REJECT" | "REQUEST_SCENARIO"
    notes: Mapped[str]
    reviewer: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=func.now())
```

**No Schema Changes:** Module 06.5 uses existing table


## Error Handling

### Error Handling Strategy

Module 06.5 introduces a **layered error handling architecture** that provides consistent, structured error responses across all API endpoints while maintaining security and debuggability.

### Error Handling Layers

```
┌─────────────────────────────────────────────┐
│ Layer 1: Global Exception Handler           │
│ - Catches all unhandled exceptions          │
│ - Returns safe generic 500 response         │
│ - Logs full exception details server-side   │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│ Layer 2: HTTP Exception Handler             │
│ - Catches FastAPI HTTPException             │
│ - Converts to ErrorResponse format          │
│ - Preserves status code and detail          │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│ Layer 3: Service Error Signaling            │
│ - Services raise HTTPException              │
│ - Business logic determines status code     │
│ - Provides user-facing error messages       │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│ Layer 4: Router Error Translation           │
│ - Thin translation layer                    │
│ - No business logic                         │
│ - Passes HTTPException to Layer 2           │
└─────────────────────────────────────────────┘
```


### Error Categories and Status Codes

#### 400 Bad Request — VALIDATION_ERROR

**When:**
- Pydantic request body validation fails
- Invalid enum value in decision
- Missing required fields

**Example:**
```json
{
  "error": "VALIDATION_ERROR",
  "detail": "Invalid decision value: must be APPROVE, REJECT, or REQUEST_SCENARIO",
  "status_code": 400
}
```

**Service Implementation:**
```python
if decision not in ["APPROVE", "REJECT", "REQUEST_SCENARIO"]:
    raise HTTPException(
        status_code=400,
        detail="Invalid decision value: must be APPROVE, REJECT, or REQUEST_SCENARIO"
    )
```


#### 404 Not Found — NOT_FOUND

**When:**
- Requested mission does not exist in database
- Requested resource ID is invalid

**Example:**
```json
{
  "error": "NOT_FOUND",
  "detail": "Mission m-12345 not found",
  "status_code": 404
}
```

**Service Implementation:**
```python
mission_state = await mission_provider.get_mission_state(mission_id)
if mission_state is None:
    raise HTTPException(status_code=404, detail=f"Mission {mission_id} not found")
```


#### 409 Conflict — INVALID_STATE

**When:**
- Decision invalid for current mission state
- Operation conflicts with business rules
- State transition not allowed

**Example:**
```json
{
  "error": "INVALID_STATE",
  "detail": "Cannot approve mission in DRAFT state. Mission must be in PENDING_APPROVAL state.",
  "status_code": 409
}
```

**Service Implementation:**
```python
if mission_state.status != MissionStatus.PENDING_APPROVAL:
    raise HTTPException(
        status_code=409,
        detail=f"Cannot approve mission in {mission_state.status} state. Mission must be in PENDING_APPROVAL state."
    )
```


#### 500 Internal Server Error — INTERNAL_ERROR

**When:**
- Unhandled Python exception
- Unexpected application error
- Programming error (not operational error)

**Example (returned to client):**
```json
{
  "error": "INTERNAL_ERROR",
  "detail": "An unexpected error occurred. Please contact support with request ID: req-abc123",
  "status_code": 500
}
```

**Security Consideration:**
- **Never expose internal exception messages or stack traces to client**
- **Log full exception details server-side with request correlation ID**
- **Generic message only in response**

**Handler Implementation:**
```python
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = str(uuid.uuid4())
    
    # Log full exception details server-side
    logger.error(
        "Unhandled exception",
        extra={
            "request_id": request_id,
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
            "traceback": traceback.format_exc(),
            "request_path": request.url.path,
            "request_method": request.method,
        }
    )
    
    # Return safe generic response to client
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_ERROR",
            "detail": f"An unexpected error occurred. Please contact support with request ID: {request_id}",
            "status_code": 500
        }
    )
```


#### 503 Service Unavailable — SERVICE_UNAVAILABLE

**When:**
- Database connection unavailable
- LLM API timeout or unreachable
- External dependency failure

**Example:**
```json
{
  "error": "SERVICE_UNAVAILABLE",
  "detail": "Database connection unavailable. Please try again in a few moments.",
  "status_code": 503
}
```

**Service Implementation:**
```python
try:
    result = await db.execute(query)
except asyncpg.exceptions.CannotConnectNowError:
    raise HTTPException(
        status_code=503,
        detail="Database connection unavailable. Please try again in a few moments."
    )
```


### Structured Error Logging

All errors are logged with structured JSON fields for observability and debugging:

**Required Fields:**
- `status_code`: HTTP status code
- `error`: Error category string
- `detail`: Error message sent to client
- `request_path`: Request URL path
- `request_method`: HTTP method

**Optional Fields (when available):**
- `mission_id`: Extracted from path parameter
- `execution_id`: Extracted from MissionState
- `request_id`: Generated correlation ID for 500 errors
- `exception_type`: Python exception class name (500 errors only)
- `traceback`: Full stack trace (500 errors only, never sent to client)

**Example Log Entry:**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "ERROR",
  "message": "HTTP exception",
  "status_code": 409,
  "error": "INVALID_STATE",
  "detail": "Cannot approve mission in DRAFT state",
  "mission_id": "m-12345",
  "request_path": "/api/v1/missions/m-12345/decision",
  "request_method": "POST"
}
```


### Frontend Error Handling

**Error Response Consumption:**

Frontend TanStack Query mutations receive ErrorResponse and display `detail` field:

```typescript
const { mutate } = useSubmitDecision();

mutate(
  { missionId, decision },
  {
    onError: (error) => {
      // error.response.data is ErrorResponse
      const errorDetail = error.response?.data?.detail || "An unexpected error occurred";
      showNotification({
        type: "error",
        message: errorDetail,
      });
    }
  }
);
```

**User-Facing Error Messages:**

| Status Code | User Message |
|-------------|--------------|
| 400 | Display `detail` from response (e.g., "Invalid decision value") |
| 404 | "Mission not found. It may have been deleted." |
| 409 | Display `detail` from response (e.g., "Cannot approve mission in current state") |
| 500 | "An unexpected error occurred. Please contact support." + request ID if available |
| 503 | "Service temporarily unavailable. Please try again in a few moments." |

**Error Display Strategy:**
- **Toast notifications** for operational errors (404, 409, 503)
- **Inline form errors** for validation errors (400)
- **Modal dialog** for critical errors (500)


### Error Handling Testing

**Test Coverage Requirements:**

1. **Unit Tests:**
   - Error handler correctly formats ErrorResponse
   - Each service method raises correct HTTPException for error conditions
   - Error logging includes all required fields

2. **Integration Tests:**
   - End-to-end error flow: service raises HTTPException → handler catches → ErrorResponse returned
   - 404: Request non-existent mission
   - 409: Submit decision for mission in wrong state
   - 500: Simulate unhandled exception

3. **Frontend Tests:**
   - TanStack Query mutation error callback displays error message
   - Error notification shows correct message for each status code


## Correctness Properties

**Property-based testing is not applicable to Module 06.5.**

This module focuses on:
- **Infrastructure wiring** (HTTP error handling configuration)
- **Frontend integration** (replacing setTimeout with API calls)
- **Type safety improvements** (dict → Pydantic model — compile-time verification)
- **Database repository interactions** (concrete data retrieval, not algorithmic transformations)

None of these areas involve pure functions with universal properties that hold across arbitrary inputs. The correctness of this module is verified through:
- **Integration tests** (infrastructure wiring, API error flows)
- **Unit tests** (specific examples and edge cases)
- **Type checking** (Mypy/Pyright for compile-time type safety)
- **Contract tests** (API response fixtures for backward compatibility)

See Testing Strategy section for detailed test coverage plan.


## Testing Strategy

### Testing Philosophy

Module 06.5 is a **production-hardening sprint** focused on:
- Infrastructure wiring (HTTP error handling)
- Frontend integration (API call replacement)
- Type safety (compile-time improvements)
- Data population (database repository interactions)

**Property-based testing is NOT appropriate** for this module because:
- No universal properties to test (infrastructure concerns, not algorithmic logic)
- Testing integration points and configuration, not pure functions
- Type changes are compile-time (Mypy/Pyright), not runtime properties
- Database interactions require concrete examples, not random input generation

**Testing approach:** Integration tests + unit tests + type checking


### Test Coverage by Work Item

#### 1. Centralized HTTP Error Handling

**Unit Tests:**
- Error handler formats ErrorResponse correctly for each status code
- Error handler logs structured JSON with all required fields
- Error handler sanitizes 500 error messages (no internal details exposed)
- Pydantic validation errors return 400 with VALIDATION_ERROR

**Integration Tests:**
- Request non-existent mission → 404 NOT_FOUND with correct ErrorResponse
- Submit decision for mission in DRAFT state → 409 INVALID_STATE
- Simulate database unavailable → 503 SERVICE_UNAVAILABLE
- Simulate unhandled exception → 500 INTERNAL_ERROR with generic message
- Verify all 12 existing endpoints return ErrorResponse on failure

**Test File:** `tests/test_error_handling.py`

**Example Integration Test:**
```python
async def test_mission_not_found_returns_404_error_response(async_client):
    """WHEN requesting non-existent mission THEN API returns 404 ErrorResponse."""
    response = await async_client.get("/api/v1/missions/m-nonexistent")
    
    assert response.status_code == 404
    assert response.json() == {
        "error": "NOT_FOUND",
        "detail": "Mission m-nonexistent not found",
        "status_code": 404
    }
```


#### 2. Frontend Decision Submission

**Unit Tests (Frontend):**
- Decision store calls `useSubmitDecision` mutation with correct payload
- Decision store invalidates correct query keys after success
- Decision store displays error notification on failure
- Decision store disables buttons during submission

**Integration Tests (Frontend):**
- Submit APPROVE decision → API receives correct payload → success confirmation shown
- Submit decision while API unavailable → error notification displays ErrorResponse detail
- Submit decision for non-existent mission → 404 error displayed
- Verify query invalidation triggers refetch of mission, timeline, governance, decisions

**Test Files:**
- `apps/web/src/features/decision-center/store/decision.store.test.ts`
- `apps/web/src/features/decision-center/DecisionConsole.test.tsx`

**Example Integration Test:**
```typescript
test('submitting APPROVE decision calls API and shows confirmation', async () => {
  const { result } = renderHook(() => useDecisionStore());
  
  await act(async () => {
    result.current.submitDecision('m-12345', 'J. Davies');
  });
  
  // Verify API call was made
  expect(mockApi.post).toHaveBeenCalledWith('/api/v1/missions/m-12345/decision', {
    decision: 'APPROVE',
    notes: expect.any(String),
    reviewer: 'J. Davies',
    timestamp: expect.any(String),
  });
  
  // Verify success state
  expect(result.current.confirmationVisible).toBe(true);
  expect(result.current.isSubmitting).toBe(false);
});
```


#### 3. Typed Audit Decisions

**Unit Tests:**
- DecisionAuditEntry serializes identically to previous dict format
- DecisionAuditEntry deserializes from existing database JSON
- DecisionEnum serializes as string, not enum object (use_enum_values=True)
- AuditMetadata.decisions accepts list[DecisionAuditEntry]

**Type Checking:**
- **Mypy strict mode** — No dict access errors after migration
- **Pyright** — All field access type-checked

**Integration Tests:**
- Create mission with DecisionAuditEntry → save to database → retrieve → verify type
- Existing mission with list[dict] → retrieve → verify deserializes to list[DecisionAuditEntry]
- GET /missions/{id} response JSON identical to pre-Module-06.5 fixtures

**Test File:** `tests/test_decision_audit_entry.py`

**Example Unit Test:**
```python
def test_decision_audit_entry_serializes_identically_to_dict():
    """WHEN DecisionAuditEntry is serialized THEN output matches previous dict format."""
    entry = DecisionAuditEntry(
        decision=DecisionEnum.APPROVE,
        notes="Flight plan approved",
        reviewer="J. Davies",
        timestamp=datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc),
        audit_id="AUD-12345678",
        override_reason=None
    )
    
    # Serialize to dict
    serialized = entry.model_dump()
    
    # Verify matches previous dict format
    assert serialized == {
        "decision": "APPROVE",  # String, not enum object
        "notes": "Flight plan approved",
        "reviewer": "J. Davies",
        "timestamp": "2024-01-15T10:30:00Z",
        "audit_id": "AUD-12345678",
        "override_reason": None
    }
```


#### 4. Timeline Dispatcher Decision

**Unit Tests:**
- TimelineService calls DecisionRepository.get_latest_decision()
- TimelineService populates dispatcher_decision when decision exists
- TimelineService sets dispatcher_decision=None when no decisions exist
- TimelineService handles repository exception gracefully (logs error, returns None)

**Integration Tests:**
- Mission with no decisions → timeline dispatcher_decision is None
- Mission with one decision → timeline dispatcher_decision is decision value
- Mission with multiple decisions → timeline dispatcher_decision is latest decision
- DecisionRepository unavailable → timeline returns with dispatcher_decision=None, does not fail

**Test File:** `tests/test_timeline_dispatcher_decision.py`

**Example Integration Test:**
```python
async def test_timeline_includes_latest_dispatcher_decision(async_client, db_session):
    """WHEN mission has decisions THEN timeline summary includes latest decision."""
    # Create mission
    mission_id = "m-12345"
    # ... create mission in database
    
    # Create two decisions
    await decision_repo.create_decision(mission_id, "REJECT", "Needs revision", "J. Davies")
    await asyncio.sleep(0.1)  # Ensure timestamp order
    await decision_repo.create_decision(mission_id, "APPROVE", "Revised plan approved", "J. Davies")
    
    # Get timeline
    response = await async_client.get(f"/api/v1/missions/{mission_id}/timeline")
    
    assert response.status_code == 200
    timeline = response.json()
    assert timeline["summary"]["dispatcher_decision"] == "APPROVE"  # Latest decision
```


### Test Execution Requirements

**Pre-Merge Criteria:**
- All 75 pre-existing tests continue passing without modification
- All new tests pass (estimated 25 new tests across 4 work items)
- Mypy strict mode passes with no errors
- Pyright passes with no type errors
- No breaking changes to API contract (verified via fixture comparison)

**CI/CD Pipeline:**
1. Run backend unit tests: `pytest apps/api/tests/`
2. Run backend type checking: `mypy apps/api/`
3. Run frontend unit tests: `npm test`
4. Run frontend type checking: `tsc --noEmit`
5. Run integration tests: `pytest apps/api/tests/integration/`
6. Verify API contract: Compare GET responses to golden fixtures


### Test Fixtures

**Reuse Existing Fixtures:**
- `async_client` — FastAPI TestClient with async support
- `db_session` — AsyncSession for database tests
- `sample_mission_state` — Valid MissionState for timeline/governance tests

**New Fixtures Required:**
- `error_handler_client` — TestClient with error handlers registered
- `mission_with_decisions` — Mission with multiple DecisionAuditEntry records
- `mock_decision_repository` — Mock repository for unit tests


### Backward Compatibility Verification

**Critical Test:**
```python
async def test_mission_response_unchanged_from_module_06(async_client):
    """WHEN getting mission THEN response JSON is byte-for-byte identical to Module 06."""
    response = await async_client.get("/api/v1/missions/m-sample")
    
    # Load golden fixture from Module 06
    with open("tests/fixtures/module_06_mission_response.json") as f:
        expected = json.load(f)
    
    # Compare
    assert response.json() == expected
```

This ensures zero breaking changes to API contract.

