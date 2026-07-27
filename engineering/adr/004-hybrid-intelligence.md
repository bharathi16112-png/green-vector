# ADR-004: Hybrid Deterministic + LLM Architecture

## Status
Accepted

## Context
Green Vector's core offering relies on precise calculations (fuel, routing, emissions, safety). While LLMs excel at synthesis, reasoning, and presentation, they are prone to hallucination when performing operational math. We needed an architecture that guarantees operational integrity while providing a compelling AI interface.

## Decision
We adopted a Hybrid Intelligence Engine.
1. **Deterministic Agents:** Calculate all routing, fuel penalties, and safety constraints using traditional algorithms and verified APIs.
2. **LLM Synthesis (Gemini):** A final Explainability Agent receives the verified facts as read-only context and produces a structured, human-readable dispatcher narrative using Gemini's Structured Outputs.

## Consequences
- **Pros:** Zero risk of hallucinated operational calculations. Guaranteed safety margins. High user trust. Explainability layer can be upgraded or swapped out without risking core logic.
- **Cons:** Requires rigorous definition of the context payload sent to the LLM. Increases overall workflow latency by adding an LLM step at the end.
