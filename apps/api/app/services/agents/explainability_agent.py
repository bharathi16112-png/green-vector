"""
Explainability Agent

MOCK IMPLEMENTATION — Module 03/04.

In Module 05, replace `generate()` with a real Gemini call that synthesises
evidence from all upstream agents into structured, human-readable explanations.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class EvidencePiece:
    source: str
    finding: str
    confidence: float
    impact: str   # "LOW" | "MEDIUM" | "HIGH"


@dataclass
class ExplainabilityResult:
    summary: str
    evidence: list[EvidencePiece] = field(default_factory=list)
    confidence: float = 0.95
    generated_at: datetime = field(default_factory=datetime.utcnow)


async def generate(
    mission_id: str,
    weather_result: dict,
    contrail_result: dict,
    fuel_result: dict,
    safety_result: dict,
) -> ExplainabilityResult:
    """
    Synthesise evidence from all agents into human-readable explainability.

    Module 05: Replace with Gemini structured output call using agent results as context.
    """
    return ExplainabilityResult(
        summary=(
            "The recommendation is driven by a high-confidence ISSR detection at FL390 "
            "and a favourable climate benefit ratio of 4.2x at FL370."
        ),
        evidence=[
            EvidencePiece(
                source="Weather Forecast",
                finding="ECMWF model shows RHi > 100% at FL390 along 55% of the planned route.",
                confidence=0.96,
                impact="HIGH",
            ),
            EvidencePiece(
                source="ISSR Prediction",
                finding="Persistent supersaturation layer confirmed between FL388–FL412 over NATL.",
                confidence=0.92,
                impact="HIGH",
            ),
            EvidencePiece(
                source="Route Optimizer",
                finding="FL370 avoidance corridor available. No airspace conflict. 2-min delay only.",
                confidence=0.89,
                impact="MEDIUM",
            ),
            EvidencePiece(
                source="Fuel Model",
                finding="Fuel penalty at FL370: +1.8% (1,130 kg). Climate benefit ratio: 4.2x.",
                confidence=0.89,
                impact="MEDIUM",
            ),
        ],
        confidence=0.95,
        generated_at=datetime.utcnow(),
    )
