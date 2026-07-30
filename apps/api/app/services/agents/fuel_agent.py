import time
import logging
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum, TradeOffMetrics, OperationalImpact, RiskLevel
from app.schemas.agent_outputs import FuelOutput
from app.services.agents.providers.fuel.bada import BADAProvider
from app.services.agents.providers.fuel.piano_x import PianoXProvider
from app.core.config import settings

logger = logging.getLogger(__name__)


class FuelAgent(BaseAgent):
    name = "Fuel Trade-off"
    version = "1.0.0"
    description = "Calculates fuel delta, CO2e reduction, cost impact, and flight time change for the recommended altitude profile."
    error_strategy = ErrorStrategy.GRACEFUL_DEGRADATION

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return FuelOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        try:
            if state.mock_mode:
                # Preserve mock behaviour for dev
                output = FuelOutput(
                    fuel_saved_kg=-720,
                    estimated_cost_saved=-500.0,
                    optimal_altitude=37000,
                )
                state.context.fuel = output

                # Populate presentation fields
                state.tradeoff = TradeOffMetrics(
                    current_altitude_ft=39000,
                    recommended_altitude_ft=37000,
                    current_fuel_kg=40000,
                    recommended_fuel_kg=40720,
                    fuel_delta_pct=1.8,
                    current_contrail_risk=RiskLevel.HIGH,
                    recommended_contrail_risk=RiskLevel.LOW,
                    current_climate_impact="High",
                    recommended_climate_impact="Low",
                    current_flight_time_min=420,
                    recommended_flight_time_min=425,
                )
                state.impact = OperationalImpact(
                    fuel_increase_kg=720.0,
                    co2e_reduction_kg=2340.0,
                    schedule_impact_min=5,
                    passenger_impact="None",
                    safety_assessment="No Impact",
                )

                state.agents.append(
                    AgentStatus(
                        agent_name=self.name,
                        status=AgentStatusEnum.COMPLETED,
                        confidence=0.89,
                        duration_ms=int((time.time() - start) * 1000),
                        summary="Mock fuel tradeoff (dev)",
                    )
                )
                return state

            # Real mode: choose provider based on settings
            provider_name = settings.fuel_provider.lower()
            if provider_name == "piano_x":
                provider = PianoXProvider()
            else:
                provider = BADAProvider()

            if state.mission is None:
                raise RuntimeError("Missing mission overview for fuel estimation")

            aircraft_model = state.mission.aircraft_model if state.mission.aircraft_model else ""
            origin = state.mission.origin
            destination = state.mission.destination

            estimate = await provider.estimate(aircraft_model, origin, destination)

            output = FuelOutput(
                fuel_saved_kg=-int(estimate.fuel_delta_kg),
                estimated_cost_saved=-(estimate.fuel_delta_kg * 0.7),
                optimal_altitude=estimate.optimal_altitude_ft,
            )
            state.context.fuel = output

            state.tradeoff = TradeOffMetrics(
                current_altitude_ft=39000,
                recommended_altitude_ft=estimate.optimal_altitude_ft,
                current_fuel_kg=estimate.fuel_burn_kg - estimate.fuel_delta_kg,
                recommended_fuel_kg=estimate.fuel_burn_kg,
                fuel_delta_pct=estimate.fuel_delta_pct,
                current_contrail_risk=RiskLevel.MEDIUM,
                recommended_contrail_risk=RiskLevel.LOW,
                current_climate_impact="High",
                recommended_climate_impact="Lower",
                current_flight_time_min=420,
                recommended_flight_time_min=420,
            )

            state.impact = OperationalImpact(
                fuel_increase_kg=estimate.fuel_delta_kg,
                co2e_reduction_kg=estimate.co2e_reduction_kg,
                schedule_impact_min=0,
                passenger_impact="None",
                safety_assessment="No Impact",
            )

            state.agents.append(
                AgentStatus(
                    agent_name=self.name,
                    status=AgentStatusEnum.COMPLETED,
                    confidence=0.85,
                    duration_ms=int((time.time() - start) * 1000),
                    summary=f"Fuel estimate from {estimate.source}",
                )
            )
            return state

        except Exception as exc:
            logger.warning("FuelAgent failed: %s", exc)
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
