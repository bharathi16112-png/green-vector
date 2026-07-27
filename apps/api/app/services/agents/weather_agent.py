import time
from app.core.config import settings
from .base import BaseAgent
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum
from app.schemas.agent_outputs import WeatherOutput

class WeatherAgent(BaseAgent):
    name = "Weather Intelligence"

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError()

        output = WeatherOutput(
            temperature=-42,
            humidity=78,
            wind_speed=120,
            turbulence="LOW"
        )
        state.context.weather = output

        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=0.94,
                duration_ms=int((time.time() - start) * 1000),
                summary="Clear conditions at LHR. Persistent ISSR layer at FL390–FL410 over North Atlantic. Headwinds averaging 65 kts."
            )
        )
        return state
