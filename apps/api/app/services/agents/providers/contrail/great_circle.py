"""Utility: great-circle intersection and simple probability heuristic."""
import math
from typing import List


def _haversine(lat1, lon1, lat2, lon2):
    R = 3440.065  # nautical miles
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


def compute_contrail_probability(route_waypoints: List[dict], polygons: List[dict]) -> tuple[float, str]:
    """Return (probability in [0.0,1.0], affected_area_description).

    Simple heuristic: if any waypoint is within ~200 nm of a polygon centroid,
    increase probability. Otherwise low.
    """
    if not polygons:
        return 0.0, "No ISSR data"

    # compute centroid of polygons (simplified)
    poly = polygons[0]
    coords = poly.get("coordinates") or []
    if not coords:
        return 0.0, "No ISSR geometry"

    avg_lat = sum(p.get("lat", 0.0) for p in coords) / len(coords)
    avg_lon = sum(p.get("lon", 0.0) for p in coords) / len(coords)

    min_dist = min(_haversine(w["latitude"], w["longitude"], avg_lat, avg_lon) for w in route_waypoints)

    if min_dist < 100:
        prob = 0.9
    elif min_dist < 300:
        prob = 0.6
    else:
        prob = 0.1

    area = f"near {avg_lat:.1f}N,{avg_lon:.1f}E"
    return prob, area
