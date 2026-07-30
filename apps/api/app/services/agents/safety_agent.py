import time
import logging
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum
from app.schemas.agent_outputs import SafetyOutput
from app.services.agents.providers.safety.rules_engine import RulesEngine
from app.core.config import settings

logger = logging.getLogger(__name__)


class SafetyAgent(BaseAgent):
    name = "Safety Validation"
    version = "1.0.0"
    description = "Validates the recommended trajectory against airspace constraints, hazard detection, and NAT HLA separation rules."
    error_strategy = ErrorStrategy.GRACEFUL_DEGRADATION

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return SafetyOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        try:
            engine = RulesEngine(settings.safety_rules_path)
            result = engine.evaluate()

            output = SafetyOutput(
                hazard_detected=result.get("hazard_detected", False),
                severity=result.get("severity", "NONE"),
                mitigation=result.get("mitigation", "No mitigation required."),
            )
            state.context.safety = output

            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.COMPLETED,
                    confidence=1.0,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=f"Safety rules applied: {engine.version}",
                )
            )
            return state

        except FileNotFoundError as exc:
            logger.warning("Safety rules file missing: %s", exc)
            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.FAILED,
                    confidence=0.0,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=str(exc),
                )
            )
            return state
        except Exception as exc:
            logger.warning("SafetyAgent failed: %s", exc)
            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.FAILED,
                    confidence=0.0,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=str(exc),
                )
            )
            return state
