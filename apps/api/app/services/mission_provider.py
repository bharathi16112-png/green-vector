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
     (Module 05.1 — legacy)   (Module 06 — active)

Provider Contracts:
    - get_state(mission_id) always returns a fully-populated MissionState
    - The caller never knows whether the state was computed or retrieved
    - invalidate(mission_id) signals that cached state is stale

Migration (Module 06):
    DatabaseMissionProvider is now the active singleton.
    CachedMissionProvider is retained for testing and local fallback.
    All callers (TimelineService, DecisionService, ReplayService, Router)
    remain unchanged — they depend only on MissionProvider.get_state().
"""

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.core.config import settings
from app.database.session import SessionLocal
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
# DatabaseMissionProvider — Module 06 (Active)
#
# Reads MissionState from the database instead of the in-process cache.
# Falls back to run_mission_orchestration() on a cache miss, then persists
# the result so subsequent reads are instant.
#
# invalidate() deletes the DB record. The next get_state() call will
# re-execute orchestration and write a fresh record — identical semantics
# to CachedMissionProvider.invalidate() but durable across restarts.
# ---------------------------------------------------------------------------

class DatabaseMissionProvider(MissionProvider):
    """
    Durable MissionProvider backed by the database (Module 06).

    Behaviour:
        get_state():
            1. Open a DB session from SessionLocal
            2. Query MissionRepository for (mission_id, workflow_version, mock_mode)
            3. HIT  → deserialise and return MissionState
            4. MISS → run_mission_orchestration() → persist result → return
        invalidate():
            1. Open a DB session
            2. Delete all records for the compound key
            3. Next get_state() will re-execute and re-persist

    All downstream services (DecisionService, TimelineService, ReplayService)
    call this through the MissionProvider interface — they are unaffected by
    the swap from CachedMissionProvider (ADR-008).
    """

    async def get_state(self, mission_id: str) -> MissionState:
        from app.repositories.mission_repository import MissionRepository

        try:
            async with SessionLocal() as session:
                repo = MissionRepository(session)
                state = await repo.get_state(
                    mission_id=mission_id,
                    workflow_version=settings.workflow_version,
                    mock_mode=settings.mock_mode,
                )

                if state is not None:
                    logger.info(
                        "DatabaseMissionProvider: DB HIT",
                        extra={
                            "mission_id": mission_id,
                            "workflow_version": settings.workflow_version,
                        },
                    )
                    return state

                logger.info(
                    "DatabaseMissionProvider: DB MISS — executing orchestration",
                    extra={
                        "mission_id": mission_id,
                        "workflow_version": settings.workflow_version,
                    },
                )
                # Check mission exists before running orchestration
                mission_record = await repo.get_mission(mission_id)
                if mission_record is None:
                    raise HTTPException(status_code=404, detail=f"Mission {mission_id} not found")
                state = await run_mission_orchestration(mission_id)
                await repo.save_state(
                    state=state,
                    workflow_version=settings.workflow_version,
                    mock_mode=settings.mock_mode,
                )
                await session.commit()
                return state
        except HTTPException:
            # Re-raise HTTPExceptions as-is (already structured errors)
            raise
        except (OperationalError, SQLAlchemyError) as exc:
            logger.error(
                "DatabaseMissionProvider: database unavailable",
                extra={"mission_id": mission_id, "error": str(exc)},
            )
            raise HTTPException(
                status_code=503,
                detail="Database connection unavailable. Please try again in a few moments.",
            ) from exc
        except Exception as exc:
            logger.warning(
                "DatabaseMissionProvider: mission not found or orchestration failed",
                extra={"mission_id": mission_id, "error": str(exc)},
            )
            raise HTTPException(
                status_code=404,
                detail=f"Mission {mission_id} not found",
            ) from exc

    def invalidate(self, mission_id: str) -> None:
        """
        Synchronous invalidate — schedules an async delete via a new event loop task.

        This is called from submit_dispatcher_decision() which is itself async.
        The actual deletion must be awaited; callers should use
        await_invalidate() when in an async context. This sync wrapper exists
        only to satisfy the MissionProvider ABC for compatibility with
        CachedMissionProvider tests.

        In normal (async) FastAPI request flow, call await_invalidate() directly.
        """
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # We are inside an async context — schedule as a background task
                loop.create_task(self._delete_from_db(mission_id))
            else:
                loop.run_until_complete(self._delete_from_db(mission_id))
        except RuntimeError:
            # No event loop — log and continue (non-critical path)
            logger.warning(
                "DatabaseMissionProvider.invalidate(): no event loop, skipping DB delete",
                extra={"mission_id": mission_id},
            )

    async def await_invalidate(self, mission_id: str) -> None:
        """
        Async version of invalidate(). Preferred in all async contexts (e.g.
        submit_dispatcher_decision). Awaitable so the delete is guaranteed
        complete before the HTTP response is returned.
        """
        await self._delete_from_db(mission_id)

    async def _delete_from_db(self, mission_id: str) -> None:
        from app.repositories.mission_repository import MissionRepository

        async with SessionLocal() as session:
            repo = MissionRepository(session)
            deleted = await repo.delete_state(
                mission_id=mission_id,
                workflow_version=settings.workflow_version,
                mock_mode=settings.mock_mode,
            )
            await session.commit()
            logger.info(
                "DatabaseMissionProvider: invalidated",
                extra={"mission_id": mission_id, "rows_deleted": deleted},
            )


# ---------------------------------------------------------------------------
# Module-level singleton
# All services import and use this instance directly.
# Module 06: swapped to DatabaseMissionProvider.
# ---------------------------------------------------------------------------

mission_provider: MissionProvider = DatabaseMissionProvider()
