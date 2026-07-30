# Requirements Document

## Introduction

Module 07 transforms the Green Vector Mission Control platform from an AI demonstration system into an enterprise-grade operational AI system. Building directly on the foundation established in Modules 01–06.5, this module introduces seven parallel capability tracks: PostgreSQL-backed persistent infrastructure, JWT-based authentication and role-based access control, a real mission data repository replacing all hardcoded fixtures, production-quality AI agents backed by live meteorological and aeronautical data sources, enterprise observability including OpenTelemetry instrumentation, a fully authenticated frontend, and a comprehensive test suite targeting ≥85% coverage.

All changes extend the existing architecture. MissionState remains the sole source of truth. MissionProvider remains the only gateway to MissionState. The mapper pattern, ADR decisions, and all existing API contracts are preserved without breaking changes.

## Glossary

- **Platform**: The Green Vector Mission Control system comprising FastAPI backend, React frontend, and PostgreSQL database.
- **PostgresSaver**: LangGraph checkpoint saver backed by PostgreSQL, replacing MemorySaver for persistent graph execution state.
- **MissionProvider**: The singleton service (DatabaseMissionProvider) that is the only gateway through which callers access MissionState. Unchanged by this module.
- **MissionState**: The locked top-level Pydantic model and single source of truth for all mission data. Unchanged by this module.
- **MissionEntity**: The new database ORM entity (`missions` table) representing a real flight dispatch mission independent of MissionState.
- **MissionRepository**: The expanded repository (already exists for MissionState cache) that now also manages MissionEntity CRUD operations.
- **Dispatcher**: A flight operations dispatcher role with authority to submit mission decisions.
- **Supervisor**: A supervisor role with read-only access to all missions and decision history.
- **Administrator**: An administrator role with access to all endpoints including administrative operations.
- **JWT**: JSON Web Token used as the bearer token for all authenticated API requests.
- **WeatherAgent**: The LangGraph node responsible for retrieving and synthesising meteorological data from NOAA, Open-Meteo, and ECMWF.
- **FuelAgent**: The LangGraph node responsible for computing fuel burn estimates using BADA performance data and optionally Piano-X adapter outputs.
- **SafetyAgent**: The LangGraph node responsible for evaluating route safety against operational rule sets.
- **ContrailAgent**: The LangGraph node responsible for ISSR polygon retrieval, great-circle route intersection, and contrail risk scoring.
- **ExplainabilityAgent**: The LangGraph node responsible for generating structured AI recommendations via Gemini with versioned prompt registry.
- **PromptRegistry**: The versioned store of prompt templates used by ExplainabilityAgent; version is auto-derived from prompt metadata.
- **CorrelationID**: A UUID propagated through all log entries for a single HTTP request to enable end-to-end tracing.
- **ExecutionID**: A UUID scoped to a single LangGraph workflow execution; already present in OrchestratorMetadata.
- **ISSR**: Ice Supersaturated Region — atmospheric zone where contrails persist; already modelled in RouteScenario.
- **BADA**: Base of Aircraft Data — EUROCONTROL performance dataset used for fuel burn modelling.
- **NOAA**: National Oceanic and Atmospheric Administration — provider of aviation weather data.
- **ECMWF**: European Centre for Medium-Range Weather Forecasts — provider of global NWP model data.
- **OpenTelemetry**: Vendor-neutral observability framework for traces, metrics, and logs.
- **Alembic**: SQLAlchemy migration tool already present in pyproject.toml; used for all schema changes in this module.
- **asyncpg**: PostgreSQL async driver; already referenced in session.py URL normalisation; activated in this module.
- **JSONB**: PostgreSQL binary JSON column type used for MissionState storage, enabling server-side JSON path queries and composite indexing.

---

## Requirements

### Requirement 1: PostgreSQL Infrastructure

**User Story:** As a platform operator, I want the application to run on PostgreSQL with connection pooling and persistent LangGraph checkpoints, so that the system is production-grade and survives restarts without losing state.

#### Acceptance Criteria

1. WHEN the `DATABASE_URL` environment variable contains a `postgresql://` or `postgres://` URI, THE Platform SHALL connect using the `asyncpg` driver without requiring code changes.

2. THE Platform SHALL use SQLAlchemy connection pool settings loaded from environment variables with the following defaults if absent: `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_POOL_TIMEOUT=30` (seconds).

3. THE Platform SHALL store the `MissionState` JSON document in a PostgreSQL `JSONB` column when running against PostgreSQL, falling back to `Text` for SQLite.

4. THE Platform SHALL define a composite index on `(mission_id, workflow_version)` on the `mission_state_cache` table to support compound key lookups without full-table scans.

5. WHEN the application starts with a PostgreSQL `DATABASE_URL`, THE Platform SHALL apply all pending Alembic migrations before accepting traffic.

6. THE PostgresSaver SHALL persist LangGraph checkpoint state to PostgreSQL such that a workflow execution resumed after a full process restart, given the same `mission_id` and `workflow_version`, produces a final `MissionState` where every field is identical to the state produced by an uninterrupted execution of the same workflow on the same input.

7. THE Platform SHALL expose an Alembic `env.py` wired to `Base.metadata` so that running `alembic revision --autogenerate` produces migration scripts that capture all new tables and column changes introduced since the last Alembic revision.

8. IF a database connection cannot be established within the configured `DB_POOL_TIMEOUT`, THEN THE Platform SHALL return HTTP 503 with error category `SERVICE_UNAVAILABLE` on all new incoming requests that require a database session. In-flight requests that have already acquired a session are unaffected by this criterion.

---

### Requirement 2: JWT Authentication

**User Story:** As a flight operations security administrator, I want all write operations and mission data access to require a valid JWT, so that only authenticated personnel can view or act on mission information.

#### Acceptance Criteria

1. WHEN a caller submits `POST /api/v1/auth/login` with a recognised username and a password that matches the bcrypt hash in the `users` table, THE Platform SHALL issue a signed JWT containing `sub`, `role`, and `exp` claims, with the token lifetime set to the integer value of `JWT_EXPIRY_MINUTES` environment variable in minutes, defaulting to 60 minutes if the variable is absent.

2. WHEN a request arrives at any `POST`, `PUT`, or `DELETE` endpoint other than `POST /api/v1/auth/login`, THE Platform SHALL reject the request with HTTP 401 and error category `UNAUTHORIZED` if no `Authorization: Bearer <token>` header is present.

3. WHEN a request arrives at `GET /api/v1/missions` or `GET /api/v1/missions/{id}`, THE Platform SHALL reject the request with HTTP 401 and error category `UNAUTHORIZED` if the `Authorization` header is absent.

4. IF the `Authorization: Bearer <token>` header is present but the token is expired, has a signature that does not verify against the platform's signing key, is structurally malformed, or uses an algorithm other than the platform's configured signing algorithm, THEN THE Platform SHALL return HTTP 401 with error category `UNAUTHORIZED`.

5. THE Platform SHALL store dispatcher user accounts in the `users` database table with bcrypt-hashed passwords; plaintext passwords SHALL NOT be stored or logged.

6. THE JWT payload SHALL include `sub` (user identifier as a non-empty string), `role` (one of `DISPATCHER`, `SUPERVISOR`, `ADMINISTRATOR`), and `exp` (expiry timestamp as a Unix epoch integer) claims.

7. IF a request to `GET /api/v1/auth/me` contains a valid `Authorization: Bearer <token>` header, THEN THE Platform SHALL return HTTP 200 with the authenticated user's profile including at minimum `sub` and `role` fields. IF the header is absent or the token is invalid, THEN THE Platform SHALL return HTTP 401 with error category `UNAUTHORIZED`.

8. IF `POST /api/v1/auth/login` receives a username that does not exist or a password that does not match the stored bcrypt hash, THEN THE Platform SHALL return HTTP 401 with error category `UNAUTHORIZED` without indicating which field was incorrect.

---

### Requirement 3: Role-Based Access Control

**User Story:** As a platform architect, I want three distinct roles with differentiated access, so that dispatchers, supervisors, and administrators each have appropriate permissions without over-privileging any role.

#### Acceptance Criteria

1. WHEN a `POST /api/v1/missions/{id}/decision` request is received, THE Platform SHALL reject it with HTTP 403 and error category `FORBIDDEN` if the authenticated user does not hold the `DISPATCHER` role.

2. WHEN a request targets any endpoint under `/api/v1/admin/`, THE Platform SHALL reject it with HTTP 403 and error category `FORBIDDEN` if the authenticated user does not hold the `ADMINISTRATOR` role.

3. IF the authenticated user holds the `SUPERVISOR` or `ADMINISTRATOR` role, THEN THE Platform SHALL permit access to all `GET /api/v1/missions/` endpoints without restriction.

4. IF the authenticated user holds the `DISPATCHER` role, THEN THE Platform SHALL permit access to all `GET /api/v1/missions/` endpoints and to `POST /api/v1/missions/{id}/decision`.

5. IF a valid JWT is presented but the `role` claim is absent or contains a value not in `{DISPATCHER, SUPERVISOR, ADMINISTRATOR}`, THEN THE Platform SHALL return HTTP 403 with error category `FORBIDDEN`.

6. THE Platform SHALL enforce role checks as FastAPI dependencies injected at the router level; service layer and repository layer code SHALL contain no role-checking logic.

7. IF the authenticated user holds the `SUPERVISOR` role and submits a `POST /api/v1/missions/{id}/decision` request, THEN THE Platform SHALL return HTTP 403 with error category `FORBIDDEN`, treating SUPERVISOR as a read-only role.

---

### Requirement 4: Mission Repository and Real Mission Data

**User Story:** As a flight dispatcher, I want the mission list to reflect real scheduled flights from the database rather than hardcoded mock data, so that operational decisions are grounded in actual flight plans.

#### Acceptance Criteria

1. THE Platform SHALL persist mission records to the database such that each record contains: `id` (UUID primary key), `flight_number`, `origin`, `destination`, `aircraft_model`, `tail_number`, `scheduled_departure` (timestamp with timezone), `scheduled_arrival` (timestamp with timezone), `route` (JSONB), `status`, `assigned_dispatcher`, and `execution_history` (JSONB array).

2. WHEN `GET /api/v1/missions` is called with a valid JWT, THE Platform SHALL return mission records sourced from the `missions` database table, not from any hardcoded list or in-process mock generator.

3. THE Platform SHALL provide a database seed script that, WHEN the `missions` table contains zero records, populates it with at least eight representative flight records; WHEN the table already contains records, the seed script SHALL perform no insertions.

4. THE MissionProvider SHALL retrieve the base mission context (`MissionOverview`) from the `missions` table via `MissionRepository` when building a `MissionState` for orchestration.

5. WHEN a mission with the requested `mission_id` does not exist in the `missions` table, THE Platform SHALL return HTTP 404 with error category `NOT_FOUND`.

6. THE Platform SHALL provide a `MissionRepository.list_missions()` method that accepts optional `status` and `assigned_dispatcher` filter parameters; WHEN filters match no records, THE Platform SHALL return an empty array rather than an error.

7. WHEN `GET /api/v1/missions` is called without filter parameters, THE Platform SHALL return all missions; WHEN called with one or more filter parameters, THE Platform SHALL return only missions matching all supplied filters. The response shape SHALL be identical in both cases.

8. Conversion between `MissionEntity` (ORM model) and `MissionOverview` (domain schema) SHALL be performed exclusively in a dedicated mapper function; router and repository code SHALL NOT contain inline field-mapping logic between these two types.

---

### Requirement 5: Real AI Agents

**User Story:** As a flight dispatcher, I want the AI agent recommendations to be grounded in live meteorological, fuel performance, and safety data, so that decisions are operationally valid rather than illustrative.

#### Acceptance Criteria

1. WHEN the `WeatherAgent` node executes, THE Platform SHALL fetch meteorological data from at least one of the configured providers (NOAA Aviation Weather API, Open-Meteo, or ECMWF) based on the route origin and destination. IF all configured providers fail to respond within their configured timeout, THEN THE Platform SHALL mark `WeatherAgent`'s `AgentStatus.status` as `FAILED` and populate `AgentStatus.summary` with the error description.

2. THE Platform SHALL implement a provider abstraction for weather data so that NOAA, Open-Meteo, and ECMWF can be selected or composed via configuration without changing `WeatherAgent` node logic.

3. WHEN the `FuelAgent` node executes, THE Platform SHALL compute fuel burn estimates using BADA performance coefficients for the aircraft type specified in `MissionOverview.aircraft_model`. IF the aircraft type is not present in the BADA dataset, THEN THE Platform SHALL fall back to a configurable default aircraft type and log a WARN entry noting the substitution.

4. WHERE a Piano-X adapter is configured, THE Platform SHALL use Piano-X output to supplement or override BADA estimates within the `FuelAgent` node.

5. WHEN the `SafetyAgent` node executes, THE Platform SHALL evaluate the proposed route against a rules engine whose rule set is loaded from a versioned configuration file. IF the rules configuration file is missing or fails to parse, THEN THE Platform SHALL mark `SafetyAgent`'s `AgentStatus.status` as `FAILED` rather than silently proceeding with no rules applied.

6. WHEN the `ContrailAgent` node executes, THE Platform SHALL retrieve ISSR polygon data from a configurable external source and compute great-circle intersections between route waypoints and each ISSR polygon. IF the ISSR data source is unavailable, THEN THE Platform SHALL mark `ContrailAgent`'s `AgentStatus.status` as `FAILED` and continue executing remaining nodes.

7. THE `ContrailAgent` SHALL express contrail risk as a probability score in the range [0.0, 1.0] derived from the intersection length ratio, ISSR relative humidity (`rhi_pct`), and `forecast_duration_min` from each `ISSRPolygon`. A score of 0.0 indicates no intersection; a score of 1.0 indicates full route overlap with maximum ISSR confidence.

8. WHEN the `ExplainabilityAgent` node executes, THE Platform SHALL invoke Gemini with the prompt template version recorded in `PromptRegistry` and return a response conforming to the existing `AIRecommendation` schema.

9. THE `ExplainabilityAgent` SHALL auto-derive `recommendation_version` from the `version` field in the active prompt's `metadata.json`, propagating the value into `OrchestratorMetadata.recommendation_version` and `DispatcherDecisionRecord.recommendation_version`.

10. IF any single agent node raises an unhandled exception, THEN THE Platform SHALL mark that agent's `AgentStatus.status` as `FAILED`, record the exception message in `AgentStatus.summary`, and continue executing all remaining nodes rather than aborting the workflow.

---

### Requirement 6: Enterprise Observability

**User Story:** As a platform operator, I want structured health endpoints, metrics, correlation IDs, and OpenTelemetry instrumentation, so that I can monitor, alert, and debug the platform in a production environment.

#### Acceptance Criteria

1. THE Platform SHALL expose `GET /api/v1/health` returning HTTP 200 with body `{"status": "ok", "version": "<api_version>", "db": "ok|degraded", "llm": "ok|degraded"}` within 200 ms.

2. IF the database connection pool has at least one live connection, THEN `GET /api/v1/ready` SHALL return HTTP 200. IF the pool has no live connections, THEN `GET /api/v1/ready` SHALL return HTTP 503.

3. THE Platform SHALL expose `GET /api/v1/metrics` returning Prometheus text-format with at minimum: request count by endpoint and HTTP method, request latency p50/p95/p99 by endpoint, active database connection count, and LLM call count and latency.

4. WHEN a request is received without an `X-Correlation-ID` header, THE Platform SHALL generate a UUID v4 and propagate it as `correlation_id` in all structured log entries emitted during that request's lifetime.

5. WHEN a request is received with an `X-Correlation-ID` header whose value is 64 characters or fewer, THE Platform SHALL use that value as `correlation_id` in all structured log entries emitted during that request's lifetime. WHEN the header value exceeds 64 characters, THE Platform SHALL truncate it to 64 characters before use.

6. THE Platform SHALL emit a structured JSON log entry for every LangGraph node execution containing the fields: `correlation_id`, `execution_id`, `mission_id`, `agent_name`, `duration_ms`, and `status` (one of `"success"` or `"error"`).

7. WHEN an HTTP request includes a `traceparent` header, THE Platform SHALL create an OpenTelemetry span as a child of the trace context decoded from that header. WHEN no `traceparent` header is present, THE Platform SHALL create a new root OpenTelemetry span for the request.

8. THE Platform SHALL instrument all LangGraph node executions with child OpenTelemetry spans nested under the parent HTTP request span.

9. IF OpenTelemetry export fails (e.g., OTLP collector unavailable), THE Platform SHALL log the failure at WARN level and continue processing without degrading the API response.

---

### Requirement 7: Authenticated Frontend

**User Story:** As a flight dispatcher using the web interface, I want to log in with my credentials, see only real missions from the database, and have all my decisions persisted immediately, so that the interface reflects the live operational state of the platform.

#### Acceptance Criteria

1. IF the user is not authenticated (no JWT present in `sessionStorage` or JWT `exp` claim is in the past), THEN THE Frontend SHALL present the login page and prevent navigation to any other route.

2. WHEN valid credentials are submitted on the login page, THE Frontend SHALL call `POST /api/v1/auth/login`, store the returned JWT in `sessionStorage`, and redirect to the mission dashboard.

3. WHEN any API call returns HTTP 401, THE Frontend SHALL clear the JWT from `sessionStorage` and redirect the user to the login page.

4. THE Frontend SHALL attach the stored JWT as an `Authorization: Bearer <token>` header to every API request made via the centralised API client module; individual components SHALL NOT construct Authorization headers directly.

5. IF a user navigates directly to any protected route and no JWT with a non-expired `exp` claim is present in `sessionStorage`, THEN THE Frontend SHALL redirect to the login page without rendering the protected view.

6. WHEN the mission dashboard mounts, THE Frontend SHALL fetch the mission list from `GET /api/v1/missions` and render only those database-sourced records; no client-side mock data generators SHALL be invoked.

7. WHEN a dispatcher submits a decision, THE Frontend SHALL optimistically update the decision history view before the API response is received, then immediately issue `POST /api/v1/missions/{id}/decision`. IF the API call fails, THE Frontend SHALL revert the optimistic update and display an error message to the user.

8. WHEN `POST /api/v1/missions/{id}/decision` returns a success response, THE Frontend SHALL invalidate the `['mission', missionId]`, `['timeline', missionId]`, `['governance', missionId]`, and `['decisions', missionId]` React Query cache keys so all four views refresh without a manual page reload.

9. WHEN login form credentials are submitted and `POST /api/v1/auth/login` returns HTTP 401, THE Frontend SHALL display an error message on the login page without storing any token and without redirecting to another route.

---

### Requirement 8: Testing and Quality

**User Story:** As a platform engineer, I want a comprehensive test suite covering all new capabilities, so that regressions are caught automatically and the platform can be released with confidence.

#### Acceptance Criteria

1. THE Platform SHALL achieve ≥85% line coverage across all Python modules under `app/` as measured by `pytest-cov`.

2. THE Platform SHALL include router integration tests for all authentication endpoints (`/auth/login`, `/auth/me`) covering the following scenarios: successful login, invalid credentials, expired token, and missing token.

3. THE Platform SHALL include router integration tests for each role-protected endpoint verifying that a request from a role lacking the required permission receives HTTP 403.

4. THE Platform SHALL include database tests for `MissionRepository.list_missions()`, `MissionRepository.save_state()`, `MissionRepository.get_state()`, and `MissionRepository.delete_state()` using an in-memory SQLite session.

5. THE Platform SHALL include LangGraph tests for each real agent node (`WeatherAgent`, `FuelAgent`, `SafetyAgent`, `ContrailAgent`, `ExplainabilityAgent`) that mock the external data source and assert: (a) the agent's `AgentStatus.status` is `COMPLETED` on a successful mock response, (b) the relevant `MissionState` fields are populated with values derived from the mock data, and (c) the agent's `AgentStatus.status` is `FAILED` when the mock raises an exception.

6. THE Platform SHALL include performance tests verifying that `GET /api/v1/missions/{id}` responds within 2000 ms at the 95th percentile under a concurrency of 10 simultaneous requests against a test database containing at least 10 stored mission records.

7. WHEN the `JWT_SECRET_KEY` environment variable is absent at application import time, THE Platform SHALL raise a `ValueError` and refuse to start. THE test suite SHALL include a test that patches `JWT_SECRET_KEY` to an absent value and asserts that importing the application configuration raises `ValueError`.

8. THE Platform SHALL include a property-based test using Hypothesis that, for any `MissionState` instance with all required fields populated, asserts `MissionState.model_validate_json(state.model_dump_json()) == state`.
