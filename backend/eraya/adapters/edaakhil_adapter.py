"""e-Daakhil API stub — consumer forum legal filing (India)."""
from __future__ import annotations

from .base import BaseAdapter, AdapterResult


class EDaakhilAdapter(BaseAdapter):

    async def file_complaint(
        self,
        incident_id: str,
        complainant_name: str,
        complaint_text: str,
        category: str = "road_safety",
    ) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={
                    "filing_id": f"EDK-MOCK-{incident_id[:8].upper()}",
                    "status": "submitted",
                    "category": category,
                    "portal_url": "https://edaakhil.nic.in/mock",
                },
                mock=True,
            )
        # Real: POST to https://edaakhil.nic.in/api/v1/complaints
        raise NotImplementedError("e-Daakhil API requires institutional registration")
