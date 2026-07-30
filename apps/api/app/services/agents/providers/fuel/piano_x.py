"""Piano-X fuel provider adapter (active only when PIANO_X_ENDPOINT is configured)"""
import httpx
import logging
from app.core.config import settings
from .base import FuelProvider, FuelEstimate

logger = logging.getLogger(__name__)


class PianoXProvider(FuelProvider):
    async def estimate(self, aircraft_model: str, origin: str, destination: str) -> FuelEstimate:
        endpoint = settings.piano_x_endpoint
        if not endpoint:
            raise NotImplementedError("Piano-X adapter inactive: PIANO_X_ENDPOINT not configured")

        url = f"{endpoint.rstrip('/')}/estimate"
        payload = {"aircraft_model": aircraft_model, "origin": origin, "destination": destination}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return FuelEstimate(
                    fuel_burn_kg=float(data.get("fuel_burn_kg", 0.0)),
                    fuel_delta_kg=float(data.get("fuel_delta_kg", 0.0)),
                    fuel_delta_pct=float(data.get("fuel_delta_pct", 0.0)),
                    co2e_reduction_kg=float(data.get("co2e_reduction_kg", 0.0)),
                    optimal_altitude_ft=int(data.get("optimal_altitude_ft", 35000)),
                    source="piano_x",
                )
        except Exception as exc:
            logger.warning("PianoXProvider failed: %s", exc)
            raise
