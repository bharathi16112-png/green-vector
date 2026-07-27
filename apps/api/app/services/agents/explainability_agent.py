import time
import logging
from datetime import datetime
from pydantic import BaseModel

from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import (
    MissionState, AgentStatus, AgentStatusEnum,
    Explainability, ExplainabilityEvidence,
    AIRecommendation, RecommendationOption, RiskLevel
)
from app.schemas.agent_outputs import ExplainabilityOutput
from app.services.llm.service import LLMService, CircuitBreakerError
from app.services.llm.prompt_registry import PromptRegistry
from app.services.llm.prompt_builder import ExplainabilityPromptBuilder

logger = logging.getLogger(__name__)

# The schema we expect Gemini to strictly return
class LLMExplainabilityResponse(BaseModel):
    explainability_summary: str
    evidence: list[ExplainabilityEvidence]
    recommended_option_label: str
    recommendation_reasoning: str
    recommendation_confidence: float
    recommendation_uncertainty: str
    options: list[RecommendationOption]


class ExplainabilityAgent(BaseAgent):
    name = "Explainability Engine"
    version = "1.1.0"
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
        llm_metadata = None

        if state.mock_mode:
            # Deterministic Mock Mode
            self._apply_deterministic_fallback(state)
        else:
            # Real LLM Generation with Circuit Breaker
            try:
                # 1. Load Prompt Definition
                prompt_def = PromptRegistry.get("explainability")
                
                # 2. Build Full Prompt with Context
                full_prompt = ExplainabilityPromptBuilder.build(prompt_def, state)
                
                # 3. Call LLM Service
                llm_service = LLMService()
                result = await llm_service.generate_async(
                    prompt=full_prompt, 
                    prompt_version=prompt_def.version,
                    response_schema=LLMExplainabilityResponse
                )
                
                # 4. Map structured response to state
                parsed: LLMExplainabilityResponse = result.parsed_response
                llm_metadata = result.metadata
                
                output = ExplainabilityOutput(
                    reasoning=parsed.explainability_summary,
                    confidence=parsed.recommendation_confidence,
                    factors=[e.finding for e in parsed.evidence]
                )
                state.context.explainability = output

                state.explainability = Explainability(
                    summary=parsed.explainability_summary,
                    evidence=parsed.evidence
                )

                state.recommendation = AIRecommendation(
                    recommended_option=parsed.recommended_option_label,
                    confidence=parsed.recommendation_confidence,
                    reasoning_summary=parsed.recommendation_reasoning,
                    uncertainty=parsed.recommendation_uncertainty,
                    generated_at=datetime.utcnow(),
                    options=parsed.options
                )
                logger.info(f"Explainability generation succeeded (cost: ${llm_metadata.estimated_cost_usd:.5f})")

            except Exception as e:
                logger.error(f"LLM generation failed, using deterministic fallback. Error: {e}")
                self._apply_deterministic_fallback(state)

        # Attach LLMMetadata if populated
        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=state.recommendation.confidence if state.recommendation else 1.0,
                duration_ms=int((time.time() - start) * 1000),
                summary="Recommendation synthesized.",
                llm_metadata=llm_metadata
            )
        )
        return state

    def _apply_deterministic_fallback(self, state: MissionState):
        """Fallback to the deterministic mock data if LLM fails or is in mock mode."""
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
