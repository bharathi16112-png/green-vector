import logging
import time

from app.schemas.agent_outputs import WeatherOutput
from app.schemas.domain import AgentStatus, AgentStatusEnum, MissionState
from app.services.agents.providers.weather.composite import CompositeWeatherProvider

from .base import BaseAgent, ErrorStrategy

logger = logging.getLogger(__name__)


class WeatherAgent(BaseAgent):
    name = "Weather Intelligence"
    version = "1.0.0"
    description = "Analyses atmospheric conditions including ISSR layers, wind, turbulence, and temperature along the route."
    error_strategy = ErrorStrategy.GRACEFUL_DEGRADATION

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return WeatherOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()
        provider = CompositeWeatherProvider()

        try:
            if state.mock_mode:
                output = WeatherOutput(
                    temperature=-42,
                    humidity=78,
                    wind_speed=120,
                    turbulence="LOW",
                )
                state.context.weather = output
                state.agents.append(
                    AgentStatus(
                        agent_name=self.name,
                        status=AgentStatusEnum.COMPLETED,
                        confidence=0.94,
                        duration_ms=int((time.time() - start) * 1000),
                        summary="Mock weather: clear conditions (dev)",
                    )
                )
                return state

            if state.mission is None:
                raise RuntimeError("Missing mission overview for weather lookup")

            origin = state.mission.origin
            destination = state.mission.destination
            data = await provider.fetch(origin, destination)

            output = WeatherOutput(
                temperature=float(data.temperature),
                humidity=float(data.humidity),
                wind_speed=float(data.wind_speed),
                turbulence=str(data.turbulence),
            )
            state.context.weather = output
            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.COMPLETED,
                    confidence=0.9,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=f"Weather from {data.source}",
                )
            )
            return state

        except Exception as exc:
            logger.warning("WeatherAgent failed: %s", exc)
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
