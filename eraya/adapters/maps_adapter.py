"""
Maps adapter — nearest hospital / police / Lok Adalat.

Primary: Google Maps Places API (free $200/month credit).
Fallback: Overpass API (OpenStreetMap, completely free, no key).
Mock mode: returns seeded Punjab locations.
"""
from __future__ import annotations

from typing import List, Optional

import httpx

from .base import BaseAdapter, AdapterResult
from eraya import config
from eraya.schemas.incident import GeoLocation, NearestPlace

_GOOGLE_NEARBY = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
_OVERPASS = "https://overpass-api.de/api/interpreter"

_MOCK_PLACES = {
    "hospital": [NearestPlace(
        name="Civil Hospital Ludhiana",
        address="Ferozepur Road, Ludhiana, Punjab 141001",
        phone="0161-2440112",
        distance_km=4.2,
        lat=30.9010, lon=75.8573,
        place_type="hospital",
    )],
    "police": [NearestPlace(
        name="Ludhiana Police Station, Division 7",
        address="Model Town, Ludhiana, Punjab",
        phone="0161-2401001",
        distance_km=2.1,
        lat=30.9141, lon=75.8540,
        place_type="police",
    )],
    "lok_adalat": [NearestPlace(
        name="District Legal Services Authority, Ludhiana",
        address="Ferozepur Road, Ludhiana, Punjab",
        phone="0161-2444112",
        distance_km=5.0,
        lat=30.9012, lon=75.8620,
        place_type="lok_adalat",
    )],
}

_PLACE_TYPE_TO_OSM = {
    "hospital": '["amenity"="hospital"]',
    "police": '["amenity"="police"]',
    "lok_adalat": '["amenity"="courthouse"]',
}


class MapsAdapter(BaseAdapter):

    async def find_nearest(
        self,
        location: GeoLocation,
        place_type: str = "hospital",
        radius_m: int = 10_000,
    ) -> AdapterResult:
        if self.mock:
            places = _MOCK_PLACES.get(place_type, [])
            return AdapterResult(
                success=True,
                data={"places": [p.model_dump() for p in places], "source": "mock"},
                mock=True,
            )

        if config.GOOGLE_MAPS_KEY:
            return await self._timed_async(
                self._google_nearby(location, place_type, radius_m)
            )
        return await self._timed_async(
            self._overpass_nearby(location, place_type, radius_m)
        )

    async def geocode(self, address: str) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={"lat": 30.9010, "lon": 75.8573, "formatted": address + " (mock)"},
                mock=True,
            )
        url = "https://nominatim.openstreetmap.org/search"
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(url, params={"q": address, "format": "json", "limit": 1},
                                  headers={"User-Agent": "ERAYA-SafetyApp/1.0"})
            r.raise_for_status()
            results = r.json()
            if not results:
                return AdapterResult(success=False, error="No geocode result")
            return AdapterResult(success=True, data={
                "lat": float(results[0]["lat"]),
                "lon": float(results[0]["lon"]),
                "formatted": results[0].get("display_name", address),
            })

    async def _google_nearby(
        self, location: GeoLocation, place_type: str, radius_m: int
    ) -> AdapterResult:
        type_map = {"hospital": "hospital", "police": "police_station", "lok_adalat": "courthouse"}
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(_GOOGLE_NEARBY, params={
                "location": f"{location.lat},{location.lon}",
                "radius": radius_m,
                "type": type_map.get(place_type, place_type),
                "key": config.GOOGLE_MAPS_KEY,
            })
            r.raise_for_status()
            data = r.json()
            places = [
                NearestPlace(
                    name=p["name"],
                    address=p.get("vicinity", ""),
                    distance_km=None,
                    lat=p["geometry"]["location"]["lat"],
                    lon=p["geometry"]["location"]["lng"],
                    place_type=place_type,
                )
                for p in data.get("results", [])[:3]
            ]
            return AdapterResult(success=True, data={"places": [p.model_dump() for p in places], "source": "google"})

    async def _overpass_nearby(
        self, location: GeoLocation, place_type: str, radius_m: int
    ) -> AdapterResult:
        tag = _PLACE_TYPE_TO_OSM.get(place_type, '["amenity"="hospital"]')
        query = (
            f'[out:json][timeout:10];'
            f'node(around:{radius_m},{location.lat},{location.lon}){tag};'
            f'out body 3;'
        )
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(_OVERPASS, data={"data": query})
            r.raise_for_status()
            elements = r.json().get("elements", [])
            places = [
                NearestPlace(
                    name=e.get("tags", {}).get("name", "Unknown"),
                    address=e.get("tags", {}).get("addr:full", ""),
                    phone=e.get("tags", {}).get("phone"),
                    lat=e.get("lat"), lon=e.get("lon"),
                    place_type=place_type,
                )
                for e in elements[:3]
            ]
            return AdapterResult(success=True, data={"places": [p.model_dump() for p in places], "source": "osm"})
