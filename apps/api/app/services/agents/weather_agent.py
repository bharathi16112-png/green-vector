import time
from app.core.config import settings
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum
from app.schemas.agent_outputs import WeatherOutput

class WeatherAgent(BaseAgent):
    name = "Weather Intelligence"
    version = "1.0.0"
    description = "Analyses atmospheric conditions including ISSR layers, wind, turbulence, and temperature along the route."
    error_strategy = ErrorStrategy.STOP_WORKFLOW

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return WeatherOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError("Real weather provider (NOAA/ECMWF) to be integrated in Module 07")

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
