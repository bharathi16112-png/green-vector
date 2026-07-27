# ADR-001: LangGraph as the Orchestration Framework

## Status
Accepted

## Context
Green Vector's core mission analysis involves multiple independent intelligence domains (Weather, Contrails, Fuel, Safety) that must be synthesized. A sequential script is brittle and difficult to observe. We need an orchestration framework to manage these complex workflows, enable future replayability, and support parallel execution.

## Decision
We chose LangGraph to orchestrate the backend agent pipeline.

## Consequences
- **Pros:** Native support for state machines (StateGraph), built-in checkpointing capabilities for future audit/replay, and straightforward integration with the Python/LangChain ecosystem.
- **Cons:** Introduces a dependency on the LangGraph library and requires agents to be modeled as graph nodes rather than simple function calls.
