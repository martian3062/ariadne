"""India 112 emergency dispatch adapter (mock schema — no public API yet)."""
from __future__ import annotations

from .base import BaseAdapter, AdapterResult
from eraya.schemas.incident import GeoLocation


class India112Adapter(BaseAdapter):

    async def dispatch(
        self,
        incident_id: str,
        category: str,
        location: GeoLocation | None,
        description: str,
        contact_phone: str | None = None,
    ) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={
                    "dispatch_id": f"112-MOCK-{incident_id[:8].upper()}",
                    "service_dispatched": category,
                    "eta_minutes": 8,
                    "operator_id": "MOCK_OP_001",
                    "location_relayed": location.model_dump() if location else None,
                },
                mock=True,
            )
        # Real implementation would POST to 112 India API once available
        raise NotImplementedError("112 India API not yet publicly documented")
