"""NOAA weather provider — stub (not yet configured)"""
from .base import WeatherProvider, WeatherData


class NOAAProvider(WeatherProvider):
    async def fetch(self, origin: str, destination: str) -> WeatherData:
        raise NotImplementedError("NOAA provider not yet configured")
