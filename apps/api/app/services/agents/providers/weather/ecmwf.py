"""ECMWF weather provider — stub (requires credentials)"""
from .base import WeatherProvider, WeatherData
from app.core.config import settings


class ECMWFProvider(WeatherProvider):
    async def fetch(self, origin: str, destination: str) -> WeatherData:
        if not settings.gemini_api_key:
            raise NotImplementedError("ECMWF requires credentials")
        # Placeholder — real ECMWF integration when credentials are configured
        return WeatherData(
            temperature=-50.0,
            humidity=65.0,
            wind_speed=60.0,
            turbulence="LOW",
            source="ecmwf",
        )
