"""
Geocoding via OSM Nominatim (free, no API key).
Adds India/BIMSTEC country bias.
"""
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "NyayaRakshak/1.0 (sandhupardeep300@gmail.com)"}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4))
async def geocode_location(location_text: str, country_bias: str = "IN") -> dict:
    """Returns {lat, lng, display_name} or raises if not found."""
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            NOMINATIM_URL,
            params={
                "q": location_text,
                "format": "json",
                "limit": 1,
                "countrycodes": country_bias,
                "addressdetails": 1,
            },
            headers=HEADERS,
        )
        resp.raise_for_status()
        results = resp.json()

    if not results:
        # Try without country bias
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                NOMINATIM_URL,
                params={"q": location_text, "format": "json", "limit": 1},
                headers=HEADERS,
            )
            results = resp.json()

    if not results:
        raise ValueError(f"Could not geocode: {location_text}")

    r = results[0]
    return {
        "lat": float(r["lat"]),
        "lng": float(r["lon"]),
        "display_name": r.get("display_name", location_text),
        "city": r.get("address", {}).get("city", ""),
        "state": r.get("address", {}).get("state", ""),
        "country": r.get("address", {}).get("country", ""),
    }
