# ADR-009: Module 06 — Decision Persistence Platform

## Status
Accepted

## Context

Through Module 05, Green Vector operated as a stateless AI demonstration. Every HTTP request to any sub-endpoint (timeline, replay, decision-summary) re-executed the full LangGraph orchestration pipeline independently. Dispatcher decisions were returned as mock audit IDs with no storage. Application restarts erased all execution history. The platform could not serve as a credible enterprise decision-support system under these conditions.

Four specific gaps were identified in the pre-implementation architectural analysis:

1. `CachedMissionProvider` stored state only in-process — lost on restart, inconsistent across workers
2. `submit_dispatcher_decision()` returned a fabricated `AUD-{hex}` with no DB write
3. `AuditMetadata.decisions` was always `[]` — the timeline mapper's dispatcher branch was dead code
4. `timeline_mapper` contained three latent bugs that would produce `AttributeError` at runtime the moment any real decision existed

## Decision

We implemented a four-layer persistence platform that transforms Green Vector from a stateless demonstration into a durable, enterprise-grade decision system, while preserving every existing ADR and API contract unchanged.

### Layer 1 — Database (SQLAlchemy async, SQLite dev / Postgres prod)

Two tables introduced in `app/database/`:
- `mission_state_cache` — stores `MissionState` as a serialised JSON document (Pydantic `model_dump_json`). Compound key: `(mission_id, workflow_version, mock_mode)`. Mirrors the `CachedMissionProvider` key exactly so the provider swap is transparent to all callers.
- `dispatcher_decisions` — append-only audit record for every dispatcher decision. Contains `audit_id`, `execution_id`, `workflow_version`, `decision`, `dispatcher`, `notes`, `recommendation_version`, and optional `llm_metadata_blob`. Records are never updated or deleted.

**Serialisation contract**: `MissionState` is stored as a single JSON blob. SQLAlchemy owns the storage boundary; Pydantic owns the schema. No manual field-to-column mapping. Reconstruction uses `MissionState.model_validate_json(blob)`.

### Layer 2 — Repositories (`app/repositories/`)

`MissionRepository` and `DecisionRepository` are the only classes that touch SQLAlchemy sessions. No SQL appears in routers, services, or mappers. This is the enforcement boundary for the repository pattern.

`DecisionRepository` is strictly append-only by design — no `update()` or `delete()` methods exist. Every decision is permanent once written, satisfying aviation audit trail requirements.

### Layer 3 — DatabaseMissionProvider

`DatabaseMissionProvider` replaces `CachedMissionProvider` as the module-level singleton in `mission_provider.py`. It implements the same `MissionProvider` ABC with identical behaviour from the caller's perspective:

- **DB hit**: deserialise and return `MissionState` — no orchestration
- **DB miss**: run orchestration → persist result → return
- **invalidate()**: delete DB record → next `get_state()` re-executes and re-persists

`CachedMissionProvider` is retained in the codebase for testing and local fallback. All 7 existing services (decision, timeline, replay, router, scenario) were not modified — they continue calling `mission_provider.get_state()` through the ABC.

### Layer 4 — Persistent Decision Flow

`submit_dispatcher_decision()` was rewritten from a mock stub to a real persistence flow:

1. Retrieves current `MissionState` (via `_get_mission_provider()`) to extract `execution_id` and LLM metadata
2. Creates an immutable `DispatcherDecisionRecord` and persists it via `DecisionRepository`
3. Rebuilds `MissionState` with the new decision appended to `audit.decisions` (as a canonical dict with keys `decision`, `notes`, `reviewer`, `timestamp`, `audit_id`)
4. Deletes the old cached record and writes the updated state to `mission_state_cache`
5. Logs the event with structured fields (`audit_id`, `execution_id`, `dispatcher`, `workflow_version`)

The `audit.decisions` dict keys were chosen to match `DispatcherDecision.model_dump()` field names (`decision`, not `action`; `notes`, not `reasoning`) so the timeline mapper reads them correctly without any schema change.

### Timeline Mapper Fixes

Three latent bugs were fixed in `timeline_mapper.py`:

| Bug | Root Cause | Fix |
|-----|-----------|-----|
| `AttributeError` on MISSION_COMPLETED | `state.decision` does not exist on `MissionState` | Use `state.orchestrator.completed_at` |
| Silent None on decision action | Dict used `action` key; `model_dump()` produces `decision` | Read `decision` with `action` as fallback |
| Silent None on decision notes | Dict used `reasoning` key; `model_dump()` produces `notes` | Read `notes` with `reasoning` as fallback |

All fixes are backwards-compatible — legacy dicts with old key names degrade gracefully.

### Governance Services (`app/services/governance/`)

Four new read-only services expose the persistent decision history:

| Endpoint | Service | Description |
|----------|---------|-------------|
| `GET /{id}/decisions` | `get_decision_history()` | Full chronological decision history |
| `GET /{id}/audit` | `get_audit_history()` | Sequenced audit event log |
| `GET /{id}/governance` | `get_governance_summary()` | High-level governance overview |
| `GET /{id}/recommendation-versions` | `get_recommendation_versions()` | AI recommendation version tracking |

All follow the established `Router → Service → Repository/MissionProvider → Mapper → DTO` chain (ADR-007). `GovernanceMapper` is a pure projection function with no side effects.

### StateManager Activation

`StateManager` in `app/services/agents/state/state_manager.py` was activated with three read-only methods over the LangGraph `MemorySaver` checkpointer:
- `get_checkpoint(execution_id)` — retrieves the final `MissionState` from LangGraph's checkpoint store
- `has_checkpoint(execution_id)` — existence check
- `list_checkpoints(execution_id)` — full step history for Module 08 replay

In `MOCK_MODE=true` (current default), checkpoints are not written by LangGraph. All methods degrade to `None`/`[]` gracefully.

### Circular Import Resolution

`mission_orchestrator.py` calls `submit_dispatcher_decision()` which needs `mission_provider`. `mission_provider.py` imports `run_mission_orchestration()` from `mission_orchestrator.py`. This is a direct circular import. Resolution: a module-level `_get_mission_provider()` getter in the orchestrator resolves lazily at call time, breaking the cycle. The getter is also patchable in tests via `mock.patch("...mission_orchestrator._get_mission_provider", ...)`.

## Consequences

### Positive

- Dispatcher decisions are now durable across application restarts
- `MissionState` is reproducible — any restart returns identical state for a given mission
- The timeline mapper's dispatcher decision branch is now live and tested
- `AuditMetadata.decisions` is populated correctly — timeline, replay, and decision-summary all reflect real history
- All 75 tests pass; no existing test was broken
- All existing frontend API contracts are unchanged
- `CachedMissionProvider` is preserved and used by existing provider tests

### Negative / Risks

- `mission_state_cache` is append-only on save but delete-on-invalidate. If `delete_state()` fails mid-transaction (e.g., DB connection drop), the old cached state remains. This is safe — `get_state()` returns the newest row — but could accumulate stale rows. A scheduled cleanup job is recommended before production.
- `datetime.utcnow()` is used in the ORM model `default=` lambdas and in `mission_orchestrator`. These produce deprecation warnings in Python 3.12. They are non-breaking today; replacing with `datetime.now(UTC)` is deferred to Module 07 along with the broader ORM migration.
- `StateManager` is only meaningful with `MOCK_MODE=false` (real LangGraph). In the current default mock mode, all checkpoint methods return empty. Module 08 must set `MOCK_MODE=false` to use replay.

## Compliance with Existing ADRs

| ADR | Preserved? | How |
|-----|-----------|-----|
| ADR-001 (LangGraph) | ✓ | Graph topology unchanged; StateManager wraps MemorySaver |
| ADR-002 (MissionState contract) | ✓ | No fields added or changed on `MissionState`; `selected` on `RecommendationOption` was always used by agents but absent from schema — additive fix only |
| ADR-003 (Backend-owned timeline) | ✓ | Timeline mapper unchanged; bugs fixed only |
| ADR-005 (HITL decision model) | ✓ | Decisions persist but dispatcher remains authoritative |
| ADR-006 (Replay engine) | ✓ | `ReplayService` still consumes `TimelineService` exclusively |
| ADR-007 (Mapper pattern) | ✓ | `GovernanceMapper` is a pure projection; no logic in routers |
| ADR-008 (MissionProvider abstraction) | ✓ | `DatabaseMissionProvider` implements the same ABC; singleton swap is the only change visible to callers |
