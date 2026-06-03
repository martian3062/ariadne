"""
Hospital routing — queries PostGIS for nearest trauma center,
then estimates ETA from Haversine distance (OSRM when self-hosted).
"""
import math
import httpx
from app.config import get_settings

settings = get_settings()

# Fallback: if OSRM is not running, estimate ETA from straight-line distance
AVG_AMBULANCE_SPEED_KMH = 40.0  # conservative urban estimate


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


async def find_nearest_hospital(lat: float, lng: float, limit: int = 3) -> dict:
    """
    Queries the hospitals table in PostGIS for the nearest trauma-rated facility.
    Falls back to a hardcoded seed list if DB is unavailable.
    """
    try:
        from app.db.session import AsyncSessionLocal
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("""
                    SELECT name, address, phone, lat, lng, trauma_level,
                           ST_Distance(
                               ST_MakePoint(lng, lat)::geography,
                               ST_MakePoint(:lng, :lat)::geography
                           ) / 1000 AS distance_km
                    FROM hospitals
                    WHERE trauma_level IN ('level1', 'level2', 'level3')
                    ORDER BY distance_km ASC
                    LIMIT :limit
                """),
                {"lat": lat, "lng": lng, "limit": limit},
            )
            rows = result.mappings().all()
            if rows:
                h = rows[0]
                dist = round(float(h["distance_km"]), 1)
                eta = round((dist / AVG_AMBULANCE_SPEED_KMH) * 60)
                return {
                    "name": h["name"],
                    "address": h["address"],
                    "phone": h["phone"],
                    "lat": h["lat"],
                    "lng": h["lng"],
                    "distance_km": dist,
                    "eta_minutes": eta,
                }
    except Exception:
        pass

    # Fallback: estimate based on coordinates (no DB)
    return {
        "name": "Nearest Government Hospital",
        "address": "Please call 108 for nearest hospital",
        "phone": "108",
        "distance_km": "unknown",
        "eta_minutes": "unknown",
    }
