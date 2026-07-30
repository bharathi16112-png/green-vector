"""BADA fuel provider — uses EUROCONTROL performance coefficients"""
import logging
from .base import FuelProvider, FuelEstimate

logger = logging.getLogger(__name__)

# Simplified BADA-inspired coefficient table
# Real BADA dataset requires EUROCONTROL license — this is representative
_BADA_COEFFICIENTS: dict[str, dict] = {
    "A350-1000":  {"base_fuel_kg": 40000, "burn_rate_kg_per_nm": 6.2, "optimal_alt_ft": 37000},
    "A350-900":   {"base_fuel_kg": 36000, "burn_rate_kg_per_nm": 5.8, "optimal_alt_ft": 37000},
    "B787-8":     {"base_fuel_kg": 32000, "burn_rate_kg_per_nm": 5.2, "optimal_alt_ft": 39000},
    "B787-9":     {"base_fuel_kg": 34000, "burn_rate_kg_per_nm": 5.5, "optimal_alt_ft": 39000},
    "B777-300ER": {"base_fuel_kg": 55000, "burn_rate_kg_per_nm": 7.8, "optimal_alt_ft": 35000},
    "A320":       {"base_fuel_kg": 12000, "burn_rate_kg_per_nm": 2.8, "optimal_alt_ft": 35000},
    "A321":       {"base_fuel_kg": 14000, "burn_rate_kg_per_nm": 3.1, "optimal_alt_ft": 35000},
}

_DEFAULT_AIRCRAFT = "B787-8"
_BASELINE_ALTITUDE_DELTA_PCT = 1.8  # Baseline: climbing to contrail-avoidance alt costs ~1.8%


class BADAProvider(FuelProvider):
    async def estimate(self, aircraft_model: str, origin: str, destination: str) -> FuelEstimate:
        coeff = _BADA_COEFFICIENTS.get(aircraft_model)
        if coeff is None:
            logger.warning(
                "BADA: aircraft type %r not found — substituting default %r",
                aircraft_model,
                _DEFAULT_AIRCRAFT,
            )
            coeff = _BADA_COEFFICIENTS[_DEFAULT_AIRCRAFT]

        base_fuel = coeff["base_fuel_kg"]
        optimal_alt = coeff["optimal_alt_ft"]
        fuel_delta_kg = base_fuel * (_BASELINE_ALTITUDE_DELTA_PCT / 100)
        co2e_reduction_kg = fuel_delta_kg * 3.25 * 0.85  # simplified climate factor

        return FuelEstimate(
            fuel_burn_kg=base_fuel + fuel_delta_kg,
            fuel_delta_kg=fuel_delta_kg,
            fuel_delta_pct=_BASELINE_ALTITUDE_DELTA_PCT,
            co2e_reduction_kg=co2e_reduction_kg,
            optimal_altitude_ft=optimal_alt,
            source="bada",
        )
