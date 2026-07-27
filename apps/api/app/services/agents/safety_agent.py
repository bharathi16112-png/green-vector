import time
from app.core.config import settings
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum
from app.schemas.agent_outputs import SafetyOutput

class SafetyAgent(BaseAgent):
    name = "Safety Validation"
    version = "1.0.0"
    description = "Validates the recommended trajectory against airspace constraints, hazard detection, and NAT HLA separation rules."
    error_strategy = ErrorStrategy.STOP_WORKFLOW

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return SafetyOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError("Real safety validation (Eurocontrol SWIM) to be integrated in Module 07")

        output = SafetyOutput(
            hazard_detected=False,
            severity="NONE",
            mitigation="FL370 is clear of significant weather."
        )
        state.context.safety = output

        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=1.0,
                duration_ms=int((time.time() - start) * 1000),
                summary="Avoidance trajectory validated against NAT HLA constraints. No separation conflicts at FL370."
            )
        )
        return state
