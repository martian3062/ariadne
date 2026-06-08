"""DigiLocker OAuth stub — document verification for legal cases."""
from __future__ import annotations

from .base import BaseAdapter, AdapterResult


class DigiLockerAdapter(BaseAdapter):

    async def get_auth_url(self, redirect_uri: str, state: str) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={"auth_url": f"https://digilocker.gov.in/mock/auth?state={state}"},
                mock=True,
            )
        from eraya import config
        return AdapterResult(success=True, data={
            "auth_url": (
                "https://api.digitallocker.gov.in/public/oauth2/1/authorize"
                f"?response_type=code&client_id={config.DIGILOCKER_CLIENT_ID}"
                f"&redirect_uri={redirect_uri}&state={state}"
            )
        })

    async def fetch_document(self, access_token: str, doc_type: str) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={"doc_type": doc_type, "doc_id": "MOCK_DL123456", "verified": True},
                mock=True,
            )
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                "https://api.digitallocker.gov.in/public/oauth2/1/file/in.gov.driving-licence",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            r.raise_for_status()
            return AdapterResult(success=True, data=r.json())
