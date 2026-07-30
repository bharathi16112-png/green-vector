"""Open-Meteo weather provider (free API, no credentials required)"""
import httpx
import logging
from .base import WeatherProvider, WeatherData

logger = logging.getLogger(__name__)

# Airport ICAO → approximate lat/lon for API calls
_AIRPORT_COORDS: dict[str, tuple[float, float]] = {
    "EGLL": (51.477500, -0.461389),
    "KJFK": (40.639722, -73.778889),
    "KBOS": (42.363056, -71.006389),
    "KLAX": (33.942536, -118.408075),
    "KORD": (41.978603, -87.904842),
    "RJTT": (35.552258, 139.779694),
    "WSSS": (1.350189, 103.994433),
    "EGPH": (55.950000, -3.372500),
    "EDDF": (50.026421, 8.543125),
}

_DEFAULT_COORDS = (51.5, -0.1)  # London as fallback


class OpenMeteoProvider(WeatherProvider):
    async def fetch(self, origin: str, destination: str) -> WeatherData:
        lat, lon = _AIRPORT_COORDS.get(origin.upper(), _DEFAULT_COORDS)
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m"
            f"&forecast_days=1"
        )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json().get("current", {})
                temp = float(data.get("temperature_2m", -42))
                humidity = float(data.get("relative_humidity_2m", 70))
                wind_speed = float(data.get("wind_speed_10m", 50))
                turbulence = "MODERATE" if wind_speed > 80 else "LOW"
                return WeatherData(
                    temperature=temp,
                    humidity=humidity,
                    wind_speed=wind_speed,
                    turbulence=turbulence,
                    source="open_meteo",
                )
        except Exception as exc:
            logger.warning("OpenMeteoProvider failed: %s", exc)
            raise
