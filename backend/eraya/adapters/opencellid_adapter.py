"""
OpenCellID adapter — cell-tower triangulation for no-GPS feature-phone users.

Free API: opencellid.org (CC BY-SA 4.0 data, free key for low usage).
Returns approximate lat/lon from MCC + MNC + LAC + CID.
Accuracy: 200m–2km depending on tower density.
"""
from __future__ import annotations

import httpx

from .base import BaseAdapter, AdapterResult
from eraya import config

_API = "https://opencellid.org/cell/get"

# Mock: Ludhiana, Punjab tower
_MOCK_LOCATION = {"lat": 30.9010, "lon": 75.8573, "accuracy_m": 800, "source": "cell_tower"}


class OpenCellIDAdapter(BaseAdapter):

    async def locate(
        self,
        mcc: int = 404,     # India MCC
        mnc: int = 20,      # Airtel Punjab
        lac: int = 4321,
        cell_id: int = 12345,
    ) -> AdapterResult:
        if self.mock:
            return AdapterResult(success=True, data=_MOCK_LOCATION, mock=True)

        params = {
            "key": config.OPENCELLID_KEY,
            "mcc": mcc, "mnc": mnc, "lac": lac, "cellid": cell_id,
            "format": "json",
        }
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(_API, params=params)
            r.raise_for_status()
            data = r.json()
            return AdapterResult(success=True, data={
                "lat": data["lat"], "lon": data["lon"],
                "accuracy_m": data.get("accuracy", 1000),
                "source": "cell_tower",
            })
