"""WeatherProvider ABC — Module 07"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class WeatherData:
    temperature: float      # Celsius at cruise altitude
    humidity: float         # Relative humidity %
    wind_speed: float       # Knots
    turbulence: str         # LOW | MODERATE | SEVERE
    source: str             # Provider name


class WeatherProvider(ABC):
    @abstractmethod
    async def fetch(self, origin: str, destination: str) -> WeatherData:
        """Fetch weather data for a route. Raises on failure."""
        ...
