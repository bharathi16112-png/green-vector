# Design Document: Module 07 — Enterprise AI Intelligence Platform

## Overview

Module 07 transforms the Green Vector Mission Control platform from an AI demonstration into an enterprise-grade operational system. All seven capability tracks extend the architecture established in Modules 01–06.5 without redesigning it.

**Architecture constraints (immutable):**

- MissionState is the single source of truth — schema locked
- MissionProvider is the only gateway to MissionState
- Mapper pattern: ORM ↔ domain conversion in dedicated mapper functions only
- No breaking changes to any existing API contract
- All existing ADRs remain in force

**What changes vs previous modules:**

- SQLite → PostgreSQL with asyncpg + connection pooling
- MemorySaver → PostgresSaver for LangGraph checkpoints
- Hardcoded mock missions → `missions` table + seed data
- Mock agents → real provider-backed agents
- No auth → JWT + RBAC middleware
- Basic health → full observability stack (OTel, Prometheus, structured logs)
- Simulated frontend decisions → real API with auth flow

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                        React Frontend                                │
│  LoginPage  MissionDashboard  MissionWorkspace  DecisionCenter       │
│  ──────────── auth.store.ts ────────────────────────────────────     │
│  apiClient.ts (attaches JWT, handles 401 redirect)                   │
└────────────────────────────┬─────────────────────────────────────────┘
                             │ HTTPS / JWT Bearer
┌────────────────────────────▼─────────────────────────────────────────┐
│                       FastAPI Backend                                │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Middleware Stack                                              │   │
│  │  CorrelationIDMiddleware → OTelMiddleware → CORSMiddleware    │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ┌──────────────┐ ┌────────────────┐ ┌──────────────────────────┐  │
│  │ auth router  │ │ missions router│ │ observability router     │  │
│  │ /auth/login  │ │ (existing)     │ │ /health /ready /metrics  │  │
│  │ /auth/me     │ │ + JWT deps     │ │                          │  │
│  └──────┬───────┘ └───────┬────────┘ └──────────────────────────┘  │
│         │                 │                                          │
│  ┌──────▼─────────────────▼──────────────────────────────────────┐  │
│  │ Service Layer                                                  │  │
│  │  MissionProvider  AgentOrchestrator  GovernanceService         │  │
│  └──────────────────────────┬───────────────────────────────────┘  │
│                             │                                        │
│  ┌──────────────────────────▼───────────────────────────────────┐   │
│  │ Agent Layer (providers)                                       │   │
│  │  WeatherAgent  FuelAgent  SafetyAgent  ContrailAgent          │   │
│  │  ExplainabilityAgent                                          │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ Repository Layer                                              │  │
│  │  MissionRepository  DecisionRepository  UserRepository        │  │
│  └───────────────────────────┬───────────────────────────────────┘  │
└───────────────────────────────┼──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                         PostgreSQL                                    │
│  missions  mission_state_cache  dispatcher_decisions  users           │
│  langgraph_checkpoints (PostgresSaver-managed)                        │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Components and Interfaces

See Parts 1–7 below for detailed component specifications.

## Part 1 — PostgreSQL Infrastructure

### 1.1 Engine & Connection Pool

**File:** `app/database/session.py` (extend existing)

The existing `_async_url()` normaliser already handles `postgresql://` → `postgresql+asyncpg://`. Module 07 extends `create_async_engine()` with pool parameters drawn from `Settings`:

```python
pool_kwargs = {}
if "sqlite" not in _engine_url:
    pool_kwargs = {
        "pool_size": settings.db_pool_size,        # default 5
        "max_overflow": settings.db_max_overflow,  # default 10
        "pool_timeout": settings.db_pool_timeout,  # default 30
        "pool_recycle": 1800,                       # recycle stale connections
    }

engine = create_async_engine(
    _engine_url,
    echo=False,
    pool_pre_ping=True,
    **pool_kwargs,
    **({"connect_args": {"check_same_thread": False}} if "sqlite" in _engine_url else {}),
)
```

New `Settings` fields added to `app/core/config.py`:

```python
db_pool_size: int = 5
db_max_overflow: int = 10
db_pool_timeout: int = 30
jwt_secret_key: str  # No default — raises ValueError if absent
jwt_algorithm: str = "HS256"
jwt_expiry_minutes: int = 60
otel_exporter_endpoint: str = ""  # Empty = no-op exporter
```

`jwt_secret_key` has no default. Pydantic-settings raises `ValidationError` at import time if the env var is absent, satisfying Requirement 8.7.

### 1.2 JSONB Column for MissionState

**File:** `app/database/models.py` (extend existing)

Replace `Text` with a dialect-aware type for `state_blob`:

```python
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import event
from sqlalchemy.types import TypeDecorator, Text as SAText

class JSONBText(TypeDecorator):
    """Uses JSONB on PostgreSQL, Text on SQLite."""
    impl = SAText
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(SAText())
```

`MissionStateCacheRecord.state_blob` changes from `Text` to `JSONBText`. Existing SQLite dev databases are unaffected.

### 1.3 Composite Index

Add to `MissionStateCacheRecord`:

```python
from sqlalchemy import Index

__table_args__ = (
    Index("ix_mission_state_cache_mission_version", "mission_id", "workflow_version"),
)
```

### 1.4 Alembic Setup

**New files:**

- `apps/api/alembic.ini` — points to `app/database/env.py`
- `apps/api/alembic/env.py` — imports `Base` from `app.database.session`
- `apps/api/alembic/versions/` — generated migration scripts

`env.py` pattern:

```python
from app.database.session import Base
from app.database import models  # noqa: ensure all models registered
target_metadata = Base.metadata
```

Lifespan in `main.py` extended: when `DATABASE_URL` starts with `postgresql`, run `alembic upgrade head` via subprocess before accepting traffic.

### 1.5 PostgresSaver

**File:** `app/services/graph/builder.py` (extend existing)

```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.memory import MemorySaver

async def get_checkpointer():
    if settings.database_url.startswith(("postgresql", "postgres")):
        conn = await asyncpg.connect(settings.database_url)
        return AsyncPostgresSaver(conn)
    return MemorySaver()
```

The graph builder uses `get_checkpointer()` at startup. `MemorySaver` is retained as fallback for SQLite dev environments.

---

## Part 2 — Authentication

### 2.1 New ORM Model: User

**File:** `app/database/models.py` (extend)

```python
class UserRecord(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)  # DISPATCHER|SUPERVISOR|ADMINISTRATOR
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

### 2.2 Auth Service

**New file:** `app/services/auth/auth_service.py`

```python
class AuthService:
    def verify_password(self, plain: str, hashed: str) -> bool: ...
    def hash_password(self, plain: str) -> str: ...  # bcrypt
    def create_access_token(self, sub: str, role: str) -> str: ...
    def decode_token(self, token: str) -> dict: ...  # raises HTTPException 401
```

Dependencies in `app/api/dependencies/auth.py`:

```python
async def get_current_user(token: str = Depends(oauth2_scheme), ...) -> UserRecord: ...
async def require_dispatcher(user: UserRecord = Depends(get_current_user)) -> UserRecord: ...
async def require_administrator(user: UserRecord = Depends(get_current_user)) -> UserRecord: ...
async def require_authenticated(user: UserRecord = Depends(get_current_user)) -> UserRecord: ...
```

### 2.3 Auth Router

**New file:** `app/api/routers/auth.py`

```
POST /api/v1/auth/login   → returns {access_token, token_type}
GET  /api/v1/auth/me      → returns {sub, role}  (requires valid JWT)
```

### 2.4 Route Protection

Existing missions router injected with auth dependencies at the router level:

```python
# GET endpoints — require any authenticated role
@router.get("", dependencies=[Depends(require_authenticated)])
@router.get("/{mission_id}", dependencies=[Depends(require_authenticated)])

# POST decision — requires DISPATCHER role
@router.post("/{mission_id}/decision", dependencies=[Depends(require_dispatcher)])

# Admin endpoints (new router)
router_admin = APIRouter(prefix="/api/v1/admin", dependencies=[Depends(require_administrator)])
```

No service or repository code changes for auth — role logic stays entirely in the dependency layer.

---

## Part 3 — Real Mission Data

### 3.1 MissionEntity ORM Model

**File:** `app/database/models.py` (extend)

```python
class MissionRecord(Base):
    __tablename__ = "missions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    flight_number: Mapped[str] = mapped_column(String(16), nullable=False)
    origin: Mapped[str] = mapped_column(String(4), nullable=False)       # ICAO
    destination: Mapped[str] = mapped_column(String(4), nullable=False)  # ICAO
    aircraft_model: Mapped[str] = mapped_column(String(32), nullable=False)
    tail_number: Mapped[str] = mapped_column(String(16), nullable=False)
    scheduled_departure: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scheduled_arrival: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    route: Mapped[str] = mapped_column(JSONBText, nullable=True)          # JSONB on PG, Text on SQLite
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    assigned_dispatcher: Mapped[str] = mapped_column(String(128), nullable=False)
    execution_history: Mapped[str] = mapped_column(JSONBText, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### 3.2 MissionRepository Extension

**File:** `app/repositories/mission_repository.py` (extend existing)

Add alongside existing `get_state` / `save_state` / `delete_state` methods:

```python
async def get_mission(self, mission_id: str) -> Optional[MissionRecord]: ...
async def list_missions(
    self,
    status: Optional[str] = None,
    assigned_dispatcher: Optional[str] = None,
) -> list[MissionRecord]: ...
async def seed_missions(self, records: list[MissionRecord]) -> int: ...
```

`list_missions()` builds the WHERE clause dynamically; returns `[]` when no matches.

### 3.3 Mapper

**New file:** `app/services/missions/mission_mapper.py`

```python
def mission_record_to_overview(record: MissionRecord) -> MissionOverview: ...
def mission_record_to_mission(record: MissionRecord) -> Mission: ...
```

No field-mapping logic in the router or repository.

### 3.4 Remove Mock Generator

`generate_mock_missions()` in `missions.py` is deleted. The `GET /api/v1/missions` handler calls:

```python
records = await mission_repo.list_missions(status=status, assigned_dispatcher=dispatcher)
return [mission_mapper.mission_record_to_mission(r) for r in records]
```

### 3.5 Seed Script

**New file:** `app/database/seed.py`

Called from lifespan after `create_all_tables()`. Inserts 8 flight records only when `missions` table is empty. Seeds use fixed UUIDs so they are idempotent across restarts.

### 3.6 MissionProvider Integration

`DatabaseMissionProvider.get_state()` calls `MissionRepository.get_mission()` to build `MissionOverview` before invoking the LangGraph workflow, instead of using the hardcoded BA117 fixture.

---

## Part 4 — Real AI Agents

### 4.1 Provider Abstraction Pattern

Each real agent follows the same provider pattern already established in `app/services/llm/providers/`:

```
app/services/agents/providers/
    weather/
        base.py          # WeatherProvider ABC
        noaa.py          # NOAA Aviation Weather API
        open_meteo.py    # Open-Meteo free API
        ecmwf.py         # ECMWF (adapter, requires credentials)
        composite.py     # Tries providers in configured order
    fuel/
        base.py          # FuelProvider ABC
        bada.py          # BADA coefficient lookup
        piano_x.py       # Piano-X adapter
    safety/
        base.py
        rules_engine.py  # Loads rules from versioned YAML config
    contrail/
        base.py
        issr_provider.py # Fetches ISSR polygon GeoJSON
        great_circle.py  # Shapely great-circle intersection
```

Provider selection via `Settings`:

```python
weather_provider: str = "open_meteo"  # noaa | open_meteo | ecmwf | composite
fuel_provider: str = "bada"           # bada | piano_x
safety_rules_path: str = "app/config/safety_rules_v1.yaml"
issr_source_url: str = ""             # empty = use bundled test polygons
```

### 4.2 Agent Node Resilience

The base class `app/services/agents/base.py` wraps each `execute()` call in a try/except:

```python
async def run(self, state: MissionState) -> MissionState:
    try:
        result = await self.execute(state)
        result.agents[-1].status = AgentStatusEnum.COMPLETED
        return result
    except Exception as exc:
        state.agents[-1].status = AgentStatusEnum.FAILED
        state.agents[-1].summary = str(exc)
        logger.error("Agent failed", extra={"agent": self.name, "error": str(exc)})
        return state  # continue graph execution
```

### 4.3 ExplainabilityAgent Prompt Versioning

`app/services/llm/prompt_registry.py` already reads `metadata.json`. Module 07 propagates `metadata["version"]` into:

- `OrchestratorMetadata.recommendation_version`
- `DispatcherDecisionRecord.recommendation_version`

`OrchestratorMetadata` gains the `recommendation_version` field (additive, non-breaking).

### 4.4 ContrailAgent ISSR Calculation

`great_circle.py` uses the `shapely` library:

- Route segments converted to `LineString` in WGS-84
- Each `ISSRPolygon.coordinates` converted to `Polygon`
- Intersection length / total route length = base ratio
- Score = `min(1.0, ratio * rhi_pct/100 * (forecast_duration_min/60))`

---

## Part 5 — Enterprise Observability

### 5.1 Middleware Stack

**New file:** `app/middleware/correlation.py`

```python
class CorrelationIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID", "")[:64] or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
```

**New file:** `app/middleware/otel.py` — wraps `OpenTelemetryMiddleware` from `opentelemetry-instrumentation-fastapi`. Gracefully no-ops when `OTEL_EXPORTER_ENDPOINT` is empty.

Registration order in `main.py`:

```python
app.add_middleware(CorrelationIDMiddleware)
app.add_middleware(OpenTelemetryMiddleware, tracer_provider=tracer_provider)
app.add_middleware(CORSMiddleware, ...)  # last (outermost)
```

### 5.2 Observability Router

**New file:** `app/api/routers/observability.py`

```
GET /api/v1/health   → HealthResponse (no auth required)
GET /api/v1/ready    → 200 or 503 (no auth required)
GET /api/v1/metrics  → Prometheus text (no auth required)
```

`/health` probes the DB with a `SELECT 1` and checks if `gemini_api_key` is set.
`/ready` checks pool via `engine.pool.checkedin()`.
`/metrics` uses `prometheus_client.generate_latest()`.

Prometheus metrics registered at module level:

```python
REQUEST_COUNT = Counter("gv_http_requests_total", "...", ["method", "endpoint"])
REQUEST_LATENCY = Histogram("gv_http_request_duration_seconds", "...", ["endpoint"])
DB_CONNECTIONS = Gauge("gv_db_connections_active", "...")
LLM_CALL_COUNT = Counter("gv_llm_calls_total", "...", ["model"])
LLM_LATENCY = Histogram("gv_llm_duration_seconds", "...", ["model"])
```

### 5.3 Structured Logging Enhancement

`_JSONFormatter` in `main.py` extended with new fields:

```python
for field in (...existing..., "agent_name", "duration_ms", "correlation_id"):
```

All agent `run()` methods emit:

```python
logger.info("agent_execution", extra={
    "correlation_id": state.execution_context.correlation_id,
    "execution_id": state.execution_context.execution_id,
    "mission_id": state.mission_id,
    "agent_name": self.name,
    "duration_ms": duration_ms,
    "status": "success" | "error",
})
```

### 5.4 OpenTelemetry Spans

```python
with tracer.start_as_current_span(f"agent.{self.name}") as span:
    span.set_attribute("mission_id", state.mission_id)
    span.set_attribute("execution_id", state.execution_context.execution_id)
    result = await self.execute(state)
```

OTLP export failure is caught in a try/except in the span exporter initialisation; failures are logged at WARN and a no-op exporter is substituted.

---

## Part 6 — Frontend Authentication

### 6.1 New Files

```
apps/web/src/
  features/
    auth/
      LoginPage.tsx           # username/password form
      ProtectedRoute.tsx      # redirects to /login if no valid JWT
  services/
    auth.service.ts           # POST /auth/login, GET /auth/me
  store/
    auth.store.ts             # Zustand: { token, user, login, logout }
  lib/
    apiClient.ts              # Axios instance — attaches Bearer, intercepts 401
```

### 6.2 apiClient.ts

```typescript
const apiClient = axios.create({ baseURL: import.meta.env.VITE_API_URL });

apiClient.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("gv_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      sessionStorage.removeItem("gv_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  },
);
```

### 6.3 Auth Store

```typescript
interface AuthState {
  token: string | null;
  user: { sub: string; role: string } | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: () => boolean;
}
```

`isAuthenticated()` checks `token !== null && jwt_decode(token).exp > Date.now() / 1000`.

### 6.4 Router (React Router v6)

```tsx
<Routes>
  <Route path="/login" element={<LoginPage />} />
  <Route element={<ProtectedRoute />}>
    <Route path="/" element={<OperationsWorkspace />} />
    <Route path="/missions/:id" element={<MissionWorkspace />} />
  </Route>
</Routes>
```

`ProtectedRoute` calls `authStore.isAuthenticated()`. If false, redirects to `/login`.

### 6.5 Mission Dashboard

`MissionQueue` component replaces its internal mock array with:

```typescript
const { data: missions } = useQuery({
  queryKey: ["missions"],
  queryFn: () => apiClient.get("/api/v1/missions").then((r) => r.data),
});
```

### 6.6 Decision Submission

`decision.store.ts` — the `submitDecision` action uses the existing `useSubmitDecision` mutation hook (added in Module 06.5). The success handler invalidates all 4 query keys:

```typescript
(["mission", missionId],
  ["timeline", missionId],
  ["governance", missionId],
  ["decisions", missionId]);
```

On API failure, the optimistic update is rolled back and an error toast is displayed.

---

## Part 7 — Testing

### 7.1 Test File Structure

```
apps/api/tests/
  auth/
    test_auth_router.py          # login success/fail, /me endpoint
    test_jwt_service.py          # token creation, expiry, invalid sig
    test_rbac.py                 # all role combinations per endpoint
  database/
    test_mission_record_repo.py  # list_missions with/without filters
    test_mission_state_repo.py   # existing tests + delete_state
  langgraph/
    test_weather_agent.py        # mocked provider, COMPLETED + FAILED paths
    test_fuel_agent.py
    test_safety_agent.py
    test_contrail_agent.py
    test_explainability_agent.py
  performance/
    test_mission_detail_perf.py  # 10 concurrent, p95 < 2000ms
  property/
    test_mission_state_roundtrip.py  # Hypothesis round-trip
  test_config_validation.py     # JWT_SECRET_KEY absent → ValueError
```

### 7.2 Fixtures

`conftest.py` extended with:

```python
@pytest.fixture
async def db_session(): ...      # in-memory SQLite AsyncSession
@pytest.fixture
def dispatcher_token(): ...      # JWT with DISPATCHER role
@pytest.fixture
def supervisor_token(): ...      # JWT with SUPERVISOR role
@pytest.fixture
def admin_token(): ...           # JWT with ADMINISTRATOR role
@pytest.fixture
async def seeded_db(db_session): ... # 10 MissionRecord rows
```

### 7.3 Coverage

`pyproject.toml` updated:

```toml
[tool.pytest.ini_options]
addopts = "--cov=app --cov-report=term-missing --cov-fail-under=85"
```

---

## Data Models

### New / Extended ORM Models

| Table                   | New in M07                    | Key Columns                                                                                                                                                                 |
| ----------------------- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `users`                 | ✅                            | id, username, hashed_password, role, is_active                                                                                                                              |
| `missions`              | ✅                            | id(UUID), flight_number, origin, destination, aircraft_model, tail_number, scheduled_departure/arrival, route(JSONB), status, assigned_dispatcher, execution_history(JSONB) |
| `mission_state_cache`   | Extended                      | state_blob → JSONBText; composite index on (mission_id, workflow_version)                                                                                                   |
| `dispatcher_decisions`  | Unchanged                     | —                                                                                                                                                                           |
| `langgraph_checkpoints` | ✅ (managed by PostgresSaver) | —                                                                                                                                                                           |

### New Domain Schemas

```python
# app/schemas/auth.py
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserProfile(BaseModel):
    sub: str
    role: str

# app/schemas/domain.py — additive only
class OrchestratorMetadata(BaseModel):
    ...  # existing fields
    recommendation_version: str = "v1"  # NEW — auto-derived from prompt metadata
```

### Config Extensions (non-breaking additions to Settings)

```python
db_pool_size: int = 5
db_max_overflow: int = 10
db_pool_timeout: int = 30
jwt_secret_key: str          # required — raises ValueError if absent
jwt_algorithm: str = "HS256"
jwt_expiry_minutes: int = 60
otel_exporter_endpoint: str = ""
weather_provider: str = "open_meteo"
fuel_provider: str = "bada"
safety_rules_path: str = "app/config/safety_rules_v1.yaml"
issr_source_url: str = ""
```

---

## Error Handling

All existing error-handling patterns from Module 06.5 are preserved. Module 07 adds:

| Scenario                   | Status                           | Error Category        |
| -------------------------- | -------------------------------- | --------------------- |
| Missing/invalid JWT        | 401                              | `UNAUTHORIZED`        |
| Valid JWT, wrong role      | 403                              | `FORBIDDEN`           |
| Invalid role claim in JWT  | 403                              | `FORBIDDEN`           |
| DB pool timeout            | 503                              | `SERVICE_UNAVAILABLE` |
| All weather providers fail | Agent FAILED, workflow continues | —                     |
| Safety rules file missing  | Agent FAILED, workflow continues | —                     |

---

## Dependency Changes

**Backend (`pyproject.toml`):**

```
python-jose[cryptography]>=3.3
passlib[bcrypt]>=1.7
asyncpg>=0.29
opentelemetry-api>=1.24
opentelemetry-sdk>=1.24
opentelemetry-instrumentation-fastapi>=0.45b0
opentelemetry-exporter-otlp-proto-grpc>=1.24
prometheus-client>=0.20
shapely>=2.0
httpx>=0.27          # for NOAA / Open-Meteo HTTP calls in agents
hypothesis>=6.100    # property-based testing
```

**Frontend (`package.json`):**

```
axios  (replaces bare fetch in apiClient)
jwt-decode  (for exp check in isAuthenticated)
```

---

## Migration Path

1. Run `alembic upgrade head` — creates `users`, `missions`, composite index on `mission_state_cache`
2. Run seed script — populates 8 missions when table is empty
3. Set `JWT_SECRET_KEY` in `.env` — required before startup
4. Set `DATABASE_URL` to PostgreSQL connection string
5. All existing SQLite dev environments continue to work (MemorySaver, Text columns, no Alembic required)

## Correctness Properties

Property 1: **MissionState round-trip** — For any `MissionState` with all required fields populated, `MissionState.model_validate_json(state.model_dump_json()) == state`. Verified by Hypothesis property-based test in `tests/property/test_mission_state_roundtrip.py`.
**Validates: Requirements 8.8**

Property 2: **Contrail score bounds** — `ContrailAgent` probability score is always in `[0.0, 1.0]`. Score of `0.0` indicates no ISSR intersection; `1.0` indicates full route overlap at maximum confidence.
**Validates: Requirements 5.7**

Property 3: **JWT claim completeness** — Any token issued by `AuthService.create_access_token` contains `sub`, `role`, and `exp`. Tokens missing any of these claims are rejected at the dependency layer before reaching any handler.
**Validates: Requirements 2.6, 2.4**

Property 4: **Agent resilience** — For any single-agent exception, the workflow MUST complete and return a `MissionState` with all other agents populated. No unhandled exception in an agent node propagates to the HTTP layer.
**Validates: Requirements 5.10**

## Testing Strategy

Tests are grouped by layer:

- **Auth tests** (`tests/auth/`) — integration tests against TestClient with an in-memory SQLite DB; cover all login, token, and role permutations.
- **Database tests** (`tests/database/`) — use `pytest-anyio` with an in-memory SQLite `AsyncSession`; cover all repository methods including filter combinations and empty-result cases.
- **LangGraph tests** (`tests/langgraph/`) — unit tests per agent node; mock the provider at the provider abstraction boundary; assert `AgentStatus.COMPLETED` and `AgentStatus.FAILED` transitions and MissionState field population.
- **Performance tests** (`tests/performance/`) — `asyncio.gather` with 10 concurrent requests against a seeded test DB; assert p95 latency < 2000ms.
- **Property tests** (`tests/property/`) — Hypothesis strategies for `MissionState` with all required fields; assert round-trip equality.
- **Config validation** (`test_config_validation.py`) — monkeypatch to remove `JWT_SECRET_KEY`; assert `ValidationError` at import.

Coverage target: ≥85% lines across all modules under `app/`, enforced by `--cov-fail-under=85`.
