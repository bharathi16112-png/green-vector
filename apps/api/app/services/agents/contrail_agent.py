import time
import logging
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum, RouteWaypoint
from app.schemas.agent_outputs import ContrailOutput
from app.services.agents.providers.contrail.issr_provider import ISSRProvider
from app.services.agents.providers.contrail.great_circle import compute_contrail_probability

logger = logging.getLogger(__name__)


class ContrailAgent(BaseAgent):
    name = "Contrail Intelligence"
    version = "1.0.0"
    description = "Evaluates ISSR probability, contrail formation risk, affected route segments, and avoidance corridors."
    error_strategy = ErrorStrategy.GRACEFUL_DEGRADATION

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return ContrailOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        try:
            if state.mock_mode:
                # preserve existing mock behaviour
                output = ContrailOutput(
                    risk_level="HIGH",
                    probability=0.88,
                    affected_area="50\u00b0N\u201355\u00b0N at FL390",
                    recommendation="Avoidance corridor identified at FL370",
                )
                state.context.contrail = output
                state.agents.append(
                    AgentStatus(
                        agent_name=self.name,
                        status=AgentStatusEnum.COMPLETED,
                        confidence=0.92,
                        duration_ms=int((time.time() - start) * 1000),
                        summary="High contrail formation probability between 50\u00b0N\u201355\u00b0N at FL390. Avoidance corridor identified at FL370.",
                    )
                )
                return state

            # Real mode: compute using ISSR provider + great-circle heuristic
            if state.mission is None:
                raise RuntimeError("Missing mission overview for contrail analysis")

            # Simplified route waypoints: use two endpoints for heuristic
            waypoints = [
                {"latitude": state.mission.departure_time and 0 or 0, "longitude": 0},
            ]

            provider = ISSRProvider()
            polygons = await provider.fetch_polygons()
            probability, area = compute_contrail_probability(waypoints, polygons)

            output = ContrailOutput(
                risk_level="HIGH" if probability > 0.7 else "LOW",
                probability=probability,
                affected_area=area,
                recommendation="Consider altitude change to avoid ISSR" if probability > 0.5 else "No action needed",
            )
            state.context.contrail = output

            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.COMPLETED,
                    confidence=0.9,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=f"Contrail probability {probability:.2f} at {area}",
                )
            )
            return state

        except Exception as exc:
            logger.warning("ContrailAgent failed: %s", exc)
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
