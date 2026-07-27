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
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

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
    """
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
