# Implementation Plan

## Overview

These tasks implement Module 07 across eight parallel tracks: PostgreSQL infrastructure, JWT authentication, role-based access control, real mission data, real AI agents, enterprise observability, frontend authentication, and testing. Each task maps to one or more requirements in `requirements.md`. All tasks extend the existing architecture — no existing files are deleted, no API contracts are changed.

## Tasks

- [ ] 1. Extend `Settings` in `app/core/config.py` with `db_pool_size` (default 5), `db_max_overflow` (default 10), `db_pool_timeout` (default 30), `jwt_secret_key` (required, no default — raises ValidationError if absent), `jwt_algorithm` (default HS256), `jwt_expiry_minutes` (default 60), and `otel_exporter_endpoint` (default empty string)
- [x] 2. Update `create_async_engine()` in `app/database/session.py` to pass `pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle=1800` for PostgreSQL connections; leave SQLite path unchanged
- [ ] 3. Add `JSONBText` dialect-aware `TypeDecorator` to `app/database/models.py` (uses JSONB on PostgreSQL, Text on SQLite); change `MissionStateCacheRecord.state_blob` from `Text` to `JSONBText`
- [ ] 4. Add composite index `ix_mission_state_cache_mission_version` on `(mission_id, workflow_version)` to `MissionStateCacheRecord.__table_args__`
- [ ] 5. Add `UserRecord` ORM model to `app/database/models.py` with columns: `id`, `username` (unique, indexed), `hashed_password`, `role`, `is_active`, `created_at`
- [ ] 6. Add `MissionRecord` ORM model to `app/database/models.py` with columns: `id` (UUID PK), `flight_number`, `origin`, `destination`, `aircraft_model`, `tail_number`, `scheduled_departure` (timestamptz), `scheduled_arrival` (timestamptz), `route` (JSONBText), `status`, `assigned_dispatcher`, `execution_history` (JSONBText), `created_at`, `updated_at`
- [ ] 7. Scaffold Alembic: create `apps/api/alembic.ini` and `apps/api/alembic/env.py` wired to `Base.metadata`; generate initial migration with `alembic revision --autogenerate -m "module07_initial"`
- [ ] 8. Extend lifespan in `app/main.py` to run `alembic upgrade head` on startup when `DATABASE_URL` starts with `postgresql`
- [ ] 9. Integrate `AsyncPostgresSaver` in `app/services/graph/builder.py`; fall back to `MemorySaver` for SQLite environments
- [ ] 10. Create `app/services/auth/auth_service.py` with `verify_password`, `hash_password` (bcrypt), `create_access_token`, `decode_token` (raises HTTP 401 on invalid/expired token)
- [ ] 11. Create `app/repositories/user_repository.py` with `get_by_username` and `create_user` methods
- [ ] 12. Create `app/api/dependencies/auth.py` with `get_current_user`, `require_dispatcher`, `require_administrator`, `require_authenticated` FastAPI dependency functions
- [ ] 13. Create `app/api/routers/auth.py` with `POST /api/v1/auth/login` (returns `TokenResponse`) and `GET /api/v1/auth/me` (returns `UserProfile`); register in `app/main.py`
- [ ] 14. Create `app/schemas/auth.py` with `TokenResponse` and `UserProfile` Pydantic models
- [ ] 15. Inject `Depends(require_authenticated)` on all `GET` mission endpoints in `app/api/routers/missions.py`; inject `Depends(require_dispatcher)` on `POST /{mission_id}/decision`
- [ ] 16. Create `app/api/routers/admin.py` with `APIRouter(prefix="/api/v1/admin", dependencies=[Depends(require_administrator)])`; register in `app/main.py`
- [ ] 17. Add `get_mission`, `list_missions` (with optional `status` and `assigned_dispatcher` filters, returns `[]` on no match), and `seed_missions` methods to `app/repositories/mission_repository.py`
- [ ] 18. Create `app/services/missions/mission_mapper.py` with `mission_record_to_overview(record: MissionRecord) -> MissionOverview` and `mission_record_to_mission(record: MissionRecord) -> Mission`
- [ ] 19. Create `app/database/seed.py` with 8 representative `MissionRecord` and 2 `UserRecord` fixtures; only inserts when the respective tables are empty; called from `app/main.py` lifespan after `create_all_tables()`
- [ ] 20. Replace `generate_mock_missions()` in `app/api/routers/missions.py` with `MissionRepository.list_missions()` + `mission_mapper.mission_record_to_mission()`
- [ ] 21. Update `DatabaseMissionProvider.get_state()` in `app/services/mission_provider.py` to call `MissionRepository.get_mission()` for `MissionOverview`; raise `HTTPException(404)` when mission not found
- [ ] 22. Create `app/services/agents/providers/weather/base.py` (`WeatherProvider` ABC), `open_meteo.py` (default — calls Open-Meteo free API), `noaa.py`, `ecmwf.py` (credential-gated), and `composite.py` (tries providers in configured order; raises on all failures)
- [ ] 23. Refactor `app/services/agents/weather_agent.py` to delegate data fetch to the configured `WeatherProvider`; mark agent `FAILED` and continue if all providers fail
- [ ] 24. Create `app/services/agents/providers/fuel/base.py` (`FuelProvider` ABC) and `bada.py` (BADA coefficient lookup; falls back to configurable default aircraft type with WARN log if type not found)
- [ ] 25. Create `app/services/agents/providers/fuel/piano_x.py` adapter (active only when `PIANO_X_ENDPOINT` is configured; otherwise no-op)
- [ ] 26. Refactor `app/services/agents/fuel_agent.py` to use configured `FuelProvider`
- [ ] 27. Create `app/config/safety_rules_v1.yaml` with initial rule set and `app/services/agents/providers/safety/rules_engine.py` (loads from versioned YAML path; marks agent `FAILED` if file missing or unparseable)
- [ ] 28. Refactor `app/services/agents/safety_agent.py` to use `rules_engine.py`
- [ ] 29. Create `app/services/agents/providers/contrail/issr_provider.py` (fetches ISSR polygon GeoJSON from configured URL; uses bundled test polygons when URL is empty) and `great_circle.py` (Shapely great-circle intersection; computes probability score in [0.0, 1.0])
- [ ] 30. Refactor `app/services/agents/contrail_agent.py` to use `issr_provider` + `great_circle`; emit probability score; mark agent `FAILED` and continue if ISSR source is unavailable
- [ ] 31. Update `app/services/agents/explainability_agent.py` to read `version` from `metadata.json` and propagate to `OrchestratorMetadata.recommendation_version` and `DispatcherDecisionRecord.recommendation_version`
- [ ] 32. Add `recommendation_version: str = "v1"` field to `OrchestratorMetadata` in `app/schemas/domain.py` (additive, non-breaking)
- [ ] 33. Update `app/services/agents/base.py` to wrap `execute()` in try/except; set `AgentStatus.FAILED` + `summary` on exception; always continue graph execution; emit structured log entry with `correlation_id`, `execution_id`, `mission_id`, `agent_name`, `duration_ms`, `status`; create OTel child span per node execution
- [ ] 34. Create `app/middleware/correlation.py` (`CorrelationIDMiddleware`): generate UUID v4 if `X-Correlation-ID` absent; truncate to 64 chars if present; store in `request.state.correlation_id`; echo back in response header
- [ ] 35. Create `app/middleware/otel.py`: initialise OTel `TracerProvider` with OTLP exporter when `otel_exporter_endpoint` is set; use no-op exporter otherwise; wrap OTLP initialisation errors with WARN log; propagate `traceparent` header into span context
- [ ] 36. Register `CorrelationIDMiddleware` and OTel middleware in `app/main.py` before CORS middleware
- [ ] 37. Create `app/services/metrics.py` with Prometheus `Counter`, `Histogram`, `Gauge` for request count (method + endpoint), request latency p50/p95/p99 (endpoint), active DB connections, LLM call count and latency
- [ ] 38. Create `app/api/routers/observability.py` with `GET /api/v1/health` (200 with `{status, version, db, llm}`), `GET /api/v1/ready` (200 or 503), `GET /api/v1/metrics` (Prometheus text); replace basic health endpoint in `app/main.py`; register router
- [ ] 39. Create `apps/web/src/lib/apiClient.ts` (Axios instance; request interceptor attaches `Authorization: Bearer`; response interceptor clears token and redirects to `/login` on 401)
- [ ] 40. Create `apps/web/src/store/auth.store.ts` (Zustand: `token`, `user`, `login`, `logout`, `isAuthenticated` — checks token present + `exp` not past)
- [ ] 41. Create `apps/web/src/services/auth.service.ts` (`login` calls `POST /api/v1/auth/login`; `getMe` calls `GET /api/v1/auth/me`)
- [ ] 42. Create `apps/web/src/features/auth/LoginPage.tsx` (username + password form; error display on 401; redirect to `/` on success)
- [ ] 43. Create `apps/web/src/features/auth/ProtectedRoute.tsx` (calls `authStore.isAuthenticated()`; renders `<Outlet>` or redirects to `/login`)
- [ ] 44. Update `apps/web/src/App.tsx` to add `/login` route and wrap all other routes in `<ProtectedRoute>`
- [ ] 45. Migrate `apps/web/src/features/ops-center/components/MissionQueue.tsx` to use `useQuery` fetching from `GET /api/v1/missions` via `apiClient`; remove all mock data generators
- [ ] 46. Confirm `apps/web/src/features/decision-center/store/decision.store.ts` invalidates all four query keys on decision success: `['mission', missionId]`, `['timeline', missionId]`, `['governance', missionId]`, `['decisions', missionId]`; add any missing keys
- [ ] 47. Create `apps/api/tests/auth/test_auth_router.py`: success login, bad credentials, expired token, missing token, `/me` success, `/me` no token
- [ ] 48. Create `apps/api/tests/auth/test_rbac.py`: SUPERVISOR 403 on decision endpoint; DISPATCHER 200 on decision endpoint; ADMINISTRATOR 200 on admin endpoint; missing/unknown role claim 403
- [ ] 49. Create `apps/api/tests/database/test_mission_record_repo.py`: `list_missions` no filter returns all; status filter; dispatcher filter; non-matching filter returns `[]`
- [ ] 50. Extend `apps/api/tests/test_db_mission_repository.py` to add `delete_state` coverage
- [ ] 51. Create `apps/api/tests/langgraph/test_weather_agent.py` — mock provider returns success: assert `COMPLETED` status and populated state fields; mock raises: assert `FAILED` status and `summary` set
- [ ] 52. Create `apps/api/tests/langgraph/test_fuel_agent.py` — same pattern as task 51
- [ ] 53. Create `apps/api/tests/langgraph/test_safety_agent.py` — same pattern; include missing-rules-file scenario
- [ ] 54. Create `apps/api/tests/langgraph/test_contrail_agent.py` — same pattern; assert probability score in [0.0, 1.0]
- [ ] 55. Create `apps/api/tests/langgraph/test_explainability_agent.py` — same pattern; assert `recommendation_version` propagated from `metadata.json`
- [ ] 56. Create `apps/api/tests/performance/test_mission_detail_perf.py`: 10 concurrent `GET /api/v1/missions/{id}` against seeded DB (≥10 records); assert p95 latency < 2000ms
- [ ] 57. Create `apps/api/tests/test_config_validation.py`: monkeypatch to remove `JWT_SECRET_KEY`; assert `ValidationError` raised on `Settings()` instantiation
- [ ] 58. Create `apps/api/tests/property/test_mission_state_roundtrip.py`: Hypothesis strategy for `MissionState` with all required fields; assert `model_validate_json(state.model_dump_json()) == state`
- [ ] 59. Update `apps/api/pyproject.toml` with `--cov-fail-under=85`; add `hypothesis`, `pytest-asyncio`, `pytest-cov` to dev dependencies if not already present

## Task Dependency Graph

```json
{
  "waves": [
    {
      "wave": 1,
      "tasks": [1, 3, 4, 5, 6, 14],
      "description": "Settings, ORM models, auth schemas — no inter-task dependencies"
    },
    {
      "wave": 2,
      "tasks": [2, 7, 10, 11],
      "description": "Engine creation (needs pool settings from 1), Alembic (needs models from 3-6), AuthService (needs jwt_secret_key from 1), UserRepository (needs UserRecord from 5)"
    },
    {
      "wave": 3,
      "tasks": [8, 9, 12, 17, 18],
      "description": "Lifespan migration (needs Alembic from 7), PostgresSaver (alongside 8), Auth dependencies (needs AuthService/UserRepository from 10-11), MissionRepository extensions (needs MissionRecord from 6), MissionMapper (needs MissionRecord from 6)"
    },
    {
      "wave": 4,
      "tasks": [13, 15, 16, 19, 22, 24, 27, 29, 34, 35, 37, 39],
      "description": "Auth router (needs deps from 12), route protection (needs deps from 12), admin router (needs deps from 12), seed script (needs models), agent providers, middleware, Prometheus metrics, frontend apiClient"
    },
    {
      "wave": 5,
      "tasks": [20, 21, 23, 25, 26, 28, 30, 31, 36, 38, 40, 41],
      "description": "Mock removal (needs list_missions from 17 and mapper from 18), MissionProvider update (needs get_mission from 17 and mapper from 18), agent refactors (need providers), middleware registration, observability router, auth store/service"
    },
    {
      "wave": 6,
      "tasks": [32, 33, 42, 43, 44, 45, 46],
      "description": "OrchestratorMetadata field (needed before base logging), agent base (needs field from 32), LoginPage/ProtectedRoute/AppRouter/MissionQueue/DecisionStore (need apiClient + auth store)"
    },
    {
      "wave": 7,
      "tasks": [47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59],
      "description": "All tests run after implementation complete; 56 depends on seed from 19"
    }
  ]
}
```

## Notes

- All backend tasks target `apps/api/`; all frontend tasks target `apps/web/`.
- SQLite dev environments continue to work throughout: `JSONBText` falls back to `Text`, `MemorySaver` is used when `DATABASE_URL` is not PostgreSQL, and Alembic is only invoked on PostgreSQL.
- Tasks 22–33 (Real AI Agents) can be developed in parallel with tasks 34–38 (Observability) and tasks 39–46 (Frontend).
- Tasks 47–59 (Testing) should begin once their corresponding implementation tasks are complete; coverage gate (`--cov-fail-under=85`) is enforced in CI.
- `shapely` must be added to `pyproject.toml` before task 29.
- `python-jose`, `passlib[bcrypt]`, `asyncpg`, `opentelemetry-*`, `prometheus-client`, `httpx` must be added to `pyproject.toml` before their respective tasks.
