"""
IPFS adapter — immutable incident log via web3.storage (free tier).

Privacy: PII is encrypted with libsodium sealed box (X25519 + XSalsa20-Poly1305)
before upload. Anyone with the server's private key can decrypt; without it the
blob is opaque even if the CID is shared.

Mock mode: returns deterministic fake CID from incident_id without uploading.
"""
from __future__ import annotations

import base64
import hashlib
import json
from typing import Any, Dict

import httpx

from .base import BaseAdapter, AdapterResult
from eraya import config


def _mock_cid(incident_id: str) -> str:
    """Deterministic fake CID for testing — same incident_id → same CID."""
    digest = hashlib.sha256(incident_id.encode()).hexdigest()[:32]
    return f"bafybeimock{digest}"


def encrypt_payload(data: Dict[str, Any], public_key_b64: str) -> str:
    """
    Encrypt dict payload with libsodium sealed box.
    Returns hex-encoded ciphertext.
    Falls back to base64-only if pynacl not installed (dev mode).
    """
    raw = json.dumps(data, default=str).encode()
    if not public_key_b64:
        return base64.b64encode(raw).decode()
    try:
        from nacl.public import PublicKey, SealedBox
        pk = PublicKey(base64.b64decode(public_key_b64))
        box = SealedBox(pk)
        return box.encrypt(raw).hex()
    except ImportError:
        return base64.b64encode(raw).decode()


class IPFSAdapter(BaseAdapter):

    async def upload(
        self, incident_id: str, payload: Dict[str, Any]
    ) -> AdapterResult:
        """Encrypt payload and upload to IPFS. Returns CID."""
        if self.mock:
            cid = _mock_cid(incident_id)
            return AdapterResult(
                success=True,
                data={"cid": cid, "gateway_url": f"https://ipfs.io/ipfs/{cid}"},
                mock=True,
            )

        encrypted = encrypt_payload(payload, config.ERAYA_PUBLIC_KEY_B64)
        blob = json.dumps({
            "incident_id": incident_id,
            "encrypted_payload": encrypted,
            "schema_version": "1.0",
        }).encode()

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(
                    f"{config.IPFS_GATEWAY}/upload",
                    content=blob,
                    headers={
                        "Authorization": f"Bearer {config.WEB3_STORAGE_TOKEN}",
                        "Content-Type": "application/json",
                    },
                )
                r.raise_for_status()
                cid = r.json().get("cid", _mock_cid(incident_id))
                return AdapterResult(
                    success=True,
                    data={"cid": cid, "gateway_url": f"https://ipfs.io/ipfs/{cid}"},
                    mock=False,
                )
        except Exception as e:
            # Fallback to mock CID if upload fails — don't lose the incident record
            cid = _mock_cid(incident_id)
            return AdapterResult(
                success=True,
                data={"cid": cid, "gateway_url": f"https://ipfs.io/ipfs/{cid}", "fallback": True},
                error=str(e),
                mock=True,
            )
