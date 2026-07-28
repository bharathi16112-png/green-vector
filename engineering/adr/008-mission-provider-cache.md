# ADR 008: MissionProvider and State Caching

## Status
Accepted

## Context
In Module 05, we introduced the `MissionState` and multiple downstream mappers (`DecisionMapper`, `TimelineMapper`, `ReplayMapper`). Each sub-endpoint (e.g., `/decision-summary`, `/timeline`) independently invoked the `run_mission_orchestration()` entrypoint. Under real LangGraph conditions, a single page load of the Mission Workspace would trigger the expensive and side-effecting AI workflow up to four times simultaneously, returning slightly different results each time.

Furthermore, we are approaching Module 06, which will introduce persistent governance and require `MissionState` to be retrieved from a database rather than computed on-the-fly.

## Decision
We introduced a `MissionProvider` abstraction that serves as the single source of truth for `MissionState` within a request context.

1. **Abstract Interface**: All services (decision, timeline, replay, and the primary router) depend on the abstract `MissionProvider.get_state(mission_id)`. They have zero knowledge of how the state is obtained.
2. **TTL Cache Implementation**: For Module 05.1, we implemented `CachedMissionProvider`, an in-process TTL cache. It invokes `run_mission_orchestration()` exactly once per mission per TTL window. 
3. **Compound Cache Key**: The cache key is composed of `mission_id | workflow_version | mock_mode`. This ensures that toggling mock mode or deploying a new workflow version correctly busts the cache.
4. **Configurable TTL**: The TTL is defined in `settings.mission_cache_ttl_seconds`, defaulting to 60s for staging and 5s for development.

## Consequences

### Positive
- Redundant, expensive AI invocations are completely eliminated.
- Page load times in the frontend are normalized; sub-requests return instantly.
- **Migration Path to Module 06**: The transition to database persistence is purely additive. We will build `DatabaseMissionProvider(MissionProvider)`, swap the singleton instance, and all downstream services will read from the database without any code changes.

### Negative / Risks
- The current cache is explicitly process-local. In a multi-worker setup (e.g., Uvicorn with multiple workers), different processes will maintain their own caches. This is acceptable for our current local development workflow and will be entirely replaced by the Module 06 database implementation before entering production.
