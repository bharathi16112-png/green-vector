import time
from app.core.config import settings
from .base import BaseAgent, ErrorStrategy
from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum, TradeOffMetrics, OperationalImpact, RiskLevel
from app.schemas.agent_outputs import FuelOutput

class FuelAgent(BaseAgent):
    name = "Fuel Trade-off"
    version = "1.0.0"
    description = "Calculates fuel delta, CO2e reduction, cost impact, and flight time change for the recommended altitude profile."
    error_strategy = ErrorStrategy.STOP_WORKFLOW

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return FuelOutput

    async def execute(self, state: MissionState) -> MissionState:
        start = time.time()

        if not settings.mock_mode:
            raise NotImplementedError("Real fuel model (BADA/Piano-X) to be integrated in Module 07")

        output = FuelOutput(
            fuel_saved_kg=-720,
            estimated_cost_saved=-500.0,
            optimal_altitude=37000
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
            recommended_flight_time_min=425
        )
        state.impact = OperationalImpact(
            fuel_increase_kg=720.0,
            co2e_reduction_kg=2340.0,
            schedule_impact_min=5,
            passenger_impact="None",
            safety_assessment="No Impact"
        )

        state.agents.append(
            AgentStatus(
                agent_name=self.name,
                status=AgentStatusEnum.COMPLETED,
                confidence=0.89,
                duration_ms=int((time.time() - start) * 1000),
                summary="Altitude reduction to FL370 results in +1.8% fuel burn. Net CO\u2082e avoided: 2,340 kg. Climate benefit ratio: 4.2x."
            )
        )
        return state
