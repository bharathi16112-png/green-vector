"""
StateManager — Module 06

Provides foundational state lifecycle operations over LangGraph's MemorySaver
checkpointer. Intentionally minimal — this class is a preparation layer for
Module 08 (Mission Replay Engine) and Module 09 (Executive Analytics).

Responsibilities (Module 06):
    - Retrieve a persisted MissionState checkpoint by thread_id (execution_id)
    - List all checkpoint snapshots for a thread (historical execution steps)
    - Report whether a checkpoint exists for a given thread

Out of scope for Module 06:
    - Full replay playback (Module 08)
    - Checkpoint diffing or analytics (Module 09)
    - Cross-mission state aggregation

Design notes:
    - StateManager wraps the LangGraph CompiledGraph.get_state() and
      get_state_history() APIs — it does NOT re-invoke the graph.
    - It is constructed with the compiled graph singleton (from get_graph())
      to ensure it reads from the same MemorySaver instance that executed
      the original workflow.
    - All methods are async to match the LangGraph async API.
    - In production (Module 08+), MemorySaver will be replaced by
      PostgresSaver. StateManager's interface will not change.

Thread ID ↔ Execution ID mapping:
    GraphExecutor sets thread_id = execution_id (the GV-MSN-XXXXXXX format).
    StateManager uses the same convention — callers pass execution_id as thread_id.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Optional

from app.schemas.domain import MissionState

if TYPE_CHECKING:
    from langgraph.graph.graph import CompiledGraph

logger = logging.getLogger(__name__)


class StateManager:
    """
    Foundational state lifecycle manager over LangGraph checkpoints.

    Module 06: read-only access to MemorySaver checkpoints.
    Module 08: will extend with replay step iteration.
    Module 09: will extend with aggregate checkpoint analytics.

    Parameters
    ----------
    graph :
        The compiled LangGraph StateGraph that owns the checkpointer.
        Pass the singleton from get_graph() — never create a new graph per call.
    """

    def __init__(self, graph: "CompiledGraph") -> None:
        self._graph = graph

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def get_checkpoint(self, execution_id: str) -> Optional[MissionState]:
        """
        Retrieves the latest MissionState checkpoint for a given execution.

        Returns None if no checkpoint exists (e.g., the execution ran with
        MOCK_MODE=true, which does not invoke LangGraph and therefore does
        not write to MemorySaver).

        Parameters
        ----------
        execution_id :
            The GV-MSN-XXXXXXX execution ID assigned by GraphExecutor.
            Used as the LangGraph thread_id.
        """
        config = {"configurable": {"thread_id": execution_id}}
        try:
            snapshot = self._graph.get_state(config)
            if snapshot is None or not snapshot.values:
                logger.debug(
                    "StateManager: no checkpoint found",
                    extra={"execution_id": execution_id},
                )
                return None

            state_values = snapshot.values
            if isinstance(state_values, dict):
                return MissionState.model_validate(state_values)
            if isinstance(state_values, MissionState):
                return state_values

            logger.warning(
                "StateManager: unexpected checkpoint value type",
                extra={"execution_id": execution_id, "type": type(state_values).__name__},
            )
            return None

        except Exception as exc:
            logger.error(
                "StateManager: checkpoint retrieval failed",
                extra={"execution_id": execution_id, "error": str(exc)},
            )
            return None

    async def has_checkpoint(self, execution_id: str) -> bool:
        """
        Returns True if a checkpoint exists for the given execution_id.
        Lightweight alternative to get_checkpoint() when only existence is needed.
        """
        state = await self.get_checkpoint(execution_id)
        return state is not None

    async def list_checkpoints(self, execution_id: str) -> list[dict[str, Any]]:
        """
        Returns a list of all checkpoint snapshots for a given execution,
        ordered from oldest to newest.

        Each dict contains:
            - config:  the LangGraph config at that checkpoint step
            - values:  partial state dict at that step (not a full MissionState)
            - next:    list of node names scheduled after this checkpoint
            - metadata: LangGraph-internal metadata (step number, source, etc.)

        Used by Module 08 replay to step through the execution history.
        The raw dict format is intentional — callers decide how to project it.

        Returns an empty list if no checkpoints exist or if MOCK_MODE was active
        (mock execution does not use LangGraph checkpointing).
        """
        config = {"configurable": {"thread_id": execution_id}}
        try:
            history = list(self._graph.get_state_history(config))
            logger.debug(
                "StateManager: checkpoint history retrieved",
                extra={"execution_id": execution_id, "steps": len(history)},
            )
            return [
                {
                    "config": snap.config,
                    "values": snap.values,
                    "next": list(snap.next),
                    "metadata": snap.metadata,
                }
                for snap in history
            ]
        except Exception as exc:
            logger.error(
                "StateManager: history retrieval failed",
                extra={"execution_id": execution_id, "error": str(exc)},
            )
            return []

    async def get_step_count(self, execution_id: str) -> int:
        """
        Returns the number of recorded checkpoint steps for an execution.
        One step per LangGraph node that completed successfully.
        """
        history = await self.list_checkpoints(execution_id)
        return len(history)


# ---------------------------------------------------------------------------
# Factory function — returns a StateManager bound to the mission graph.
# Import lazily to avoid circular imports at module load.
# Module 08 will add a scenario_state_manager for the scenario graph.
# ---------------------------------------------------------------------------

def get_mission_state_manager() -> StateManager:
    """
    Returns a StateManager bound to the compiled mission graph singleton.

    Only meaningful when MOCK_MODE=false (LangGraph path).
    In mock mode, checkpoints are not written — StateManager methods return
    None / empty lists gracefully.
    """
    from app.services.graph.builder import get_graph
    return StateManager(graph=get_graph())
