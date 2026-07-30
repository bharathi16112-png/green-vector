"""Composite weather provider — tries each provider in order, raises last exception if all fail"""
import logging
from .base import WeatherProvider, WeatherData
from .open_meteo import OpenMeteoProvider
from .noaa import NOAAProvider
from .ecmwf import ECMWFProvider

logger = logging.getLogger(__name__)


class CompositeWeatherProvider(WeatherProvider):
    """Tries providers in order: OpenMeteo → NOAA → ECMWF.
    Returns the first successful result; raises the last exception if all fail.
    """

    def __init__(self, providers: list[WeatherProvider] | None = None) -> None:
        if providers is None:
            providers = [OpenMeteoProvider(), NOAAProvider(), ECMWFProvider()]
        if not providers:
            raise ValueError("CompositeWeatherProvider requires at least one provider")
        self._providers = providers

    async def fetch(self, origin: str, destination: str) -> WeatherData:
        last_exc: Exception = RuntimeError("No providers configured")
        for provider in self._providers:
            try:
                return await provider.fetch(origin, destination)
            except Exception as exc:
                logger.warning("Provider %s failed: %s", type(provider).__name__, exc)
                last_exc = exc
        raise last_exc
