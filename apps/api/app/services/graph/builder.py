"""
Mission Graph Builder

Constructs and compiles the LangGraph StateGraph for mission orchestration.
No business logic lives here — this module owns topology only.

Design decisions:
  - Graph is compiled ONCE at module level and reused via get_graph() (Rec 2).
    Compilation is expensive; per-request compilation would be wasteful.
  - MemorySaver checkpointer enables replay-ready execution from day one (Rec 7).
    No operational data is persisted; upgrade to PostgresSaver in a future milestone.
  - GraphState = MissionState alias keeps the graph layer decoupled from the
    public API schema. If LangGraph ever needs orchestration-only fields,
    extend GraphState without touching MissionState (Rec 12).
  - Node names use full operational terminology for self-documenting visualisations
    and logs (Rec 9).
  - get_checkpointer() is an async helper for runtime PostgreSQL checkpointer
    injection. The module-level singleton always uses MemorySaver because
    AsyncPostgresSaver requires a running event loop at compile time (Rec 7).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.core.config import settings
from app.schemas.domain import MissionState
from app.services.graph.nodes import (
    contrail_analysis_node,
    explainability_generation_node,
    fuel_tradeoff_node,
    safety_validation_node,
    weather_intelligence_node,
)

if TYPE_CHECKING:
    from langgraph.graph.graph import CompiledGraph

# ---------------------------------------------------------------------------
# Optional PostgreSQL checkpointer — import guard so the module loads fine
# when asyncpg / langgraph-checkpoint-postgres are not installed.
# ---------------------------------------------------------------------------
try:
    import asyncpg  # noqa: F401 — presence check only
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
    _POSTGRES_AVAILABLE = True
except ImportError:
    _POSTGRES_AVAILABLE = False
    AsyncPostgresSaver = None  # type: ignore[assignment,misc]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# GraphState alias (Rec 12)
# Today: identical to MissionState.
# Future: extend here without touching the public API schema.
# ---------------------------------------------------------------------------
GraphState = MissionState


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_mission_graph() -> "CompiledGraph":
    """
    Builds and compiles the mission StateGraph.

    Topology:
        START
          └─► weather_intelligence
                └─► contrail_analysis
                      └─► fuel_tradeoff
                            └─► safety_validation
                                  └─► explainability_generation
                                            └─► END

    Called once at module import. Do NOT call per-request.

    NOTE: MemorySaver is always used here because this function is synchronous
    and AsyncPostgresSaver requires a running event loop.  For PostgreSQL
    persistence, call get_checkpointer() at request time and pass the
    returned checkpointer to graph.compile() in a dedicated async factory.
    """
    # MemorySaver is the correct choice for the module-level compile.
    # For PostgreSQL environments, the checkpointer can be swapped at runtime
    # via get_checkpointer() — see that function's docstring for details.
    checkpointer = MemorySaver()

    graph: StateGraph = StateGraph(GraphState)

    # Register nodes
    graph.add_node("weather_intelligence",      weather_intelligence_node)
    graph.add_node("contrail_analysis",         contrail_analysis_node)
    graph.add_node("fuel_tradeoff",             fuel_tradeoff_node)
    graph.add_node("safety_validation",         safety_validation_node)
    graph.add_node("explainability_generation", explainability_generation_node)

    # Define edges
    graph.add_edge(START,                       "weather_intelligence")
    graph.add_edge("weather_intelligence",      "contrail_analysis")
    graph.add_edge("contrail_analysis",         "fuel_tradeoff")
    graph.add_edge("fuel_tradeoff",             "safety_validation")
    graph.add_edge("safety_validation",         "explainability_generation")
    graph.add_edge("explainability_generation", END)

    return graph.compile(checkpointer=checkpointer)


# ---------------------------------------------------------------------------
# Runtime checkpointer factory (Module 07)
# ---------------------------------------------------------------------------

async def get_checkpointer():
    """
    Returns the appropriate LangGraph checkpointer for the current environment.

    - PostgreSQL (``database_url`` starts with ``postgresql`` or ``postgres``):
      Returns an ``AsyncPostgresSaver`` connected via ``settings.database_url``.
      Requires ``asyncpg`` and ``langgraph-checkpoint-postgres`` to be installed.
      Falls back to ``MemorySaver`` with a warning if either is missing or the
      connection cannot be established.

    - All other environments (SQLite, etc.):
      Returns ``MemorySaver()``.

    This function is intended for async request handlers or lifespan hooks that
    need a persistent checkpointer.  The module-level singleton (``get_graph``)
    always uses ``MemorySaver`` because ``AsyncPostgresSaver`` requires a live
    event loop at compile time.
    """
    db_url: str = settings.database_url

    if db_url.startswith(("postgresql", "postgres")):
        if not _POSTGRES_AVAILABLE:
            logger.warning(
                "PostgreSQL database_url detected but asyncpg / "
                "langgraph-checkpoint-postgres are not installed. "
                "Falling back to MemorySaver."
            )
            return MemorySaver()

        try:
            checkpointer = AsyncPostgresSaver.from_conn_string(db_url)
            logger.info("AsyncPostgresSaver initialised for checkpointing.")
            return checkpointer
        except Exception as exc:  # pragma: no cover
            logger.warning(
                "Failed to create AsyncPostgresSaver (%s). "
                "Falling back to MemorySaver.",
                exc,
            )
            return MemorySaver()

    return MemorySaver()


# ---------------------------------------------------------------------------
# Singleton compiled graph (Rec 2)
# Compiled once — reused across all requests via get_graph().
# ---------------------------------------------------------------------------

_graph: "CompiledGraph | None" = None


def get_graph() -> "CompiledGraph":
    """
    Returns the module-level singleton compiled graph.

    Thread-safe for async FastAPI usage: the Python GIL ensures _graph
    is set only once even under concurrent startup requests.
    """
    global _graph
    if _graph is None:
        _graph = build_mission_graph()
    return _graph


# ---------------------------------------------------------------------------
# Architecture visualisation (Rec 8)
# ---------------------------------------------------------------------------

def export_graph_diagram(
    output_path: str = "engineering/architecture/mission_graph.mmd",
) -> str:
    """
    Exports a Mermaid diagram of the compiled mission graph.

    Usage (from project root):
        uv run python -c "
        from app.services.graph.builder import export_graph_diagram
        export_graph_diagram()
        "

    Returns the Mermaid diagram string.
    """
    compiled = get_graph()
    mermaid_text: str = compiled.get_graph().draw_mermaid()

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(mermaid_text, encoding="utf-8")

    print(f"Graph diagram written to: {path.resolve()}")
    return mermaid_text
