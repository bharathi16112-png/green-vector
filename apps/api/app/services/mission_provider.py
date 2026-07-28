"""
MissionProvider

The single access point for MissionState across all downstream services.
Eliminates the re-invocation bug where Timeline, Replay, Decision, and
Scenario services each independently executed the full orchestration workflow.

Architecture:
    ┌─────────────────────────────────────────────┐
    │              MissionProvider (ABC)           │
    │       get_state(mission_id) → MissionState  │
    └─────────────────────────────────────────────┘
                        ▲
              ┌─────────┴──────────┐
              │                    │
    CachedMissionProvider    DatabaseMissionProvider
     (Module 05.1 — now)      (Module 06 — DB read)

Provider Contracts:
    - get_state(mission_id) always returns a fully-populated MissionState
    - The caller never knows whether the state was computed or retrieved
    - invalidate(mission_id) signals that cached state is stale

Migration Path:
    Module 06: swap CachedMissionProvider for DatabaseMissionProvider.
    All callers (TimelineService, DecisionService, ReplayService, Router)
    remain unchanged because they depend only on MissionProvider.get_state().
"""

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.core.config import settings
from app.schemas.domain import MissionState
from app.services.orchestrators.mission_orchestrator import run_mission_orchestration

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cache Key
# Compound key: mission_id + workflow_version + mock_mode
# Prevents stale state from being served when the execution mode or workflow
# version changes between requests (e.g., switching MOCK_MODE on/off).
# ---------------------------------------------------------------------------

def _make_cache_key(mission_id: str) -> str:
    return f"{mission_id}|{settings.workflow_version}|{settings.mock_mode}"


# ---------------------------------------------------------------------------
# Cache Entry
# ---------------------------------------------------------------------------

@dataclass
class _CacheEntry:
    state: MissionState
    created_at: float = field(default_factory=time.monotonic)

    def is_expired(self, ttl_seconds: int) -> bool:
        if ttl_seconds == 0:
            return True  # TTL=0 means no caching
        return (time.monotonic() - self.created_at) > ttl_seconds


# ---------------------------------------------------------------------------
# Abstract Base
# ---------------------------------------------------------------------------

class MissionProvider(ABC):
    """
    Abstract interface for retrieving MissionState.

    All services (TimelineService, DecisionService, ReplayService) depend on
    this interface, not on any specific implementation. This makes it trivial
    to swap CachedMissionProvider for DatabaseMissionProvider in Module 06
    without touching any downstream service code.
    """

    @abstractmethod
    async def get_state(self, mission_id: str) -> MissionState:
        """Returns a fully-populated MissionState for the given mission."""
        ...

    @abstractmethod
    def invalidate(self, mission_id: str) -> None:
        """
        Evicts cached state for a mission, forcing re-fetch on next get_state().
        Call after a dispatcher decision modifies mission state (Module 06).
        """
        ...


# ---------------------------------------------------------------------------
# CachedMissionProvider
# In-process, process-local TTL cache.
#
# IMPORTANT: This cache is process-local. In a multi-worker deployment
# (e.g., Gunicorn with multiple Uvicorn worker processes), each worker
# maintains its own cache with no cross-process synchronisation.
# This is acceptable for the current single-worker development deployment.
# Module 06's DatabaseMissionProvider will be process-agnostic by design.
# ---------------------------------------------------------------------------

class CachedMissionProvider(MissionProvider):
    """
    Runs orchestration at most once per (mission_id, workflow_version, mock_mode)
    within the configured TTL window. All subsequent requests receive the
    cached MissionState instantly.

    Cache key includes workflow_version and mock_mode to prevent collisions
    when the execution mode or workflow version changes between requests.
    """

    _cache: dict[str, _CacheEntry] = {}

    async def get_state(self, mission_id: str) -> MissionState:
        key = _make_cache_key(mission_id)
        entry = self._cache.get(key)
        ttl = settings.mission_cache_ttl_seconds

        if entry and not entry.is_expired(ttl):
            logger.debug(
                "MissionProvider cache HIT",
                extra={"mission_id": mission_id, "workflow_version": settings.workflow_version}
            )
            return entry.state

        logger.info(
            "MissionProvider cache MISS — executing orchestration",
            extra={"mission_id": mission_id, "workflow_version": settings.workflow_version}
        )
        state = await run_mission_orchestration(mission_id)
        self._cache[key] = _CacheEntry(state=state)
        return state

    def invalidate(self, mission_id: str) -> None:
        key = _make_cache_key(mission_id)
        evicted = self._cache.pop(key, None)
        if evicted:
            logger.info(
                "MissionProvider cache INVALIDATED",
                extra={"mission_id": mission_id}
            )

    def clear(self) -> None:
        """Clears all cached state. Use in tests to ensure isolation."""
        self._cache.clear()


# ---------------------------------------------------------------------------
# Module-level singleton
# All services import and use this instance directly.
# Replace with DatabaseMissionProvider() in Module 06.
# ---------------------------------------------------------------------------

mission_provider: MissionProvider = CachedMissionProvider()
