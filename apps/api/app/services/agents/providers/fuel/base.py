"""FuelProvider ABC — Module 07"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class FuelEstimate:
    fuel_burn_kg: float         # Total fuel burn for route
    fuel_delta_kg: float        # Delta vs baseline (negative = savings)
    fuel_delta_pct: float       # % delta vs baseline
    co2e_reduction_kg: float    # CO2e avoided
    optimal_altitude_ft: int    # Recommended cruise altitude
    source: str                 # Provider name


class FuelProvider(ABC):
    @abstractmethod
    async def estimate(self, aircraft_model: str, origin: str, destination: str) -> FuelEstimate:
        """Estimate fuel for route. Raises on failure."""
        ...
