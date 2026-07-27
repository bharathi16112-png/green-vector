import time
from app.core.config import settings
from .base import BaseAgent
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum
from app.schemas.agent_outputs import ContrailOutput

class ContrailAgent(BaseAgent):
    name = "Contrail Intelligence"

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError()

        output = ContrailOutput(
            risk_level="HIGH",
            probability=0.88,
            affected_area="50°N–55°N at FL390",
            recommendation="Avoidance corridor identified at FL370"
        )
        state.context.contrail = output

        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=0.92,
                duration_ms=int((time.time() - start) * 1000),
                summary="High contrail formation probability between 50°N–55°N at FL390. Avoidance corridor identified at FL370."
            )
        )
        return state
