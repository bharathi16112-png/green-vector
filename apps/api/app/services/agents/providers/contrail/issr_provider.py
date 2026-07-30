"""ISSR provider — fetches GeoJSON polygons from configured URL or returns bundled test polygons."""
import httpx
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


class ISSRProvider:
    def __init__(self, source_url: str | None = None) -> None:
        self._url = source_url or settings.issr_source_url

    async def fetch_polygons(self) -> list[dict]:
        """Returns a list of polygon descriptors. Each descriptor is a dict.

        If no URL configured, return a small bundled test polygon.
        """
        if not self._url:
            # Bundled test polygon (very small illustrative example)
            return [
                {
                    "id": "test-1",
                    "coordinates": [
                        {"lat": 50.0, "lon": -10.0},
                        {"lat": 55.0, "lon": -5.0},
                        {"lat": 53.0, "lon": -2.0},
                    ],
                    "risk_level": "HIGH",
                }
            ]

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self._url)
                resp.raise_for_status()
                data = resp.json()
                # Expect GeoJSON FeatureCollection or a list of polygons
                features = data.get("features") if isinstance(data, dict) else data
                polygons = []
                if isinstance(features, list):
                    for f in features:
                        polygons.append({"id": f.get("id"), "geometry": f.get("geometry")})
                return polygons
        except Exception as exc:
            logger.warning("ISSRProvider failed to fetch: %s", exc)
            raise
