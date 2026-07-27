import time
from datetime import datetime
from app.core.config import settings
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import (
    MissionState, AgentStatus, AgentStatusEnum,
    Explainability, ExplainabilityEvidence,
    AIRecommendation, RecommendationOption, RiskLevel
)
from app.schemas.agent_outputs import ExplainabilityOutput

class ExplainabilityAgent(BaseAgent):
    name = "Explainability Engine"
    version = "1.0.0"
    description = "Synthesizes agent outputs into a human-readable reasoning chain, evidence list, and dispatcher recommendation."
    error_strategy = ErrorStrategy.PARTIAL_COMPLETION

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return ExplainabilityOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError("Real reasoning (Gemini) to be integrated in Module 07")

        output = ExplainabilityOutput(
            reasoning="Strong consensus among weather, contrail, and fuel agents.",
            confidence=0.91,
            factors=["ISSR at FL390", "Cost is minimal", "Safety validated"]
        )
        state.context.explainability = output

        state.explainability = Explainability(
            summary="Strong consensus among weather, contrail, and fuel agents. Altitude change is highly leveraged for climate benefit.",
            evidence=[
                ExplainabilityEvidence(
                    source="ECMWF Weather Data", impact="HIGH",
                    finding="High confidence ISSR layer detected at FL390-FL410.",
                    confidence=0.96
                ),
                ExplainabilityEvidence(
                    source="Flight Dynamics", impact="MEDIUM",
                    finding="Fuel penalty for FL370 is well within contingency limits (+1.8%).",
                    confidence=0.89
                ),
                ExplainabilityEvidence(
                    source="Eurocontrol", impact="HIGH",
                    finding="NAT HLA airspace clears FL370 for this specific time window.",
                    confidence=1.0
                )
            ]
        )

        state.recommendation = AIRecommendation(
            recommended_option="Climate Optimized",
            confidence=0.91,
            reasoning_summary="Strong consensus among weather, contrail, and fuel agents. Altitude change is highly leveraged for climate benefit.",
            uncertainty="Slight uncertainty in ISSR layer thickness, but avoidance margin at FL370 is sufficient.",
            generated_at=datetime.utcnow(),
            options=[
                RecommendationOption(
                    label="Current Plan", action="Maintain FL390", altitude_ft=39000,
                    fuel_delta_pct=0.0, co2e_reduction_kg=0.0, contrail_risk=RiskLevel.HIGH,
                    confidence=0.9, notes="Original flight plan.", selected=False
                ),
                RecommendationOption(
                    label="Alternative A", action="Descend to FL370", altitude_ft=37000,
                    fuel_delta_pct=1.8, co2e_reduction_kg=2340.0, contrail_risk=RiskLevel.LOW,
                    confidence=0.92, notes="Optimal tradeoff.", selected=True
                )
            ]
        )

        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=0.91,
                duration_ms=int((time.time() - start) * 1000),
                summary="Recommendation synthesized: 91% confidence for FL370 avoidance."
            )
        )
        return state
