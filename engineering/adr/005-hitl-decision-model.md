# ADR-005: Human-in-the-Loop Decision Model

## Status
Accepted

## Context
Aviation operations are highly regulated and safety-critical. A fully autonomous AI dispatcher altering flight paths and fuel loads without human review introduces unacceptable regulatory and safety risks. 

## Decision
We adopted a Human-in-the-Loop (HITL) model. The Green Vector platform acts as an advisory system ("AI Co-Pilot") rather than an autonomous decision maker.
1. The AI pipeline evaluates the mission and synthesizes a recommendation.
2. The human dispatcher reviews the recommendation, underlying evidence, and alternatives.
3. The dispatcher must explicitly accept, modify, or reject the AI's recommendation.

## Consequences
- **Pros:** Aligns with current aviation regulations (e.g., FAA/EASA). Ensures accountability remains with the human dispatcher. Builds trust incrementally.
- **Cons:** Does not achieve full automation, requiring human bandwidth for every mission decision.
