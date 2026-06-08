"""
CHRONICLER — memory-B analog.

Builds immutable incident timeline, encrypts PII, uploads to IPFS.
Returns recovery code that a user can use on any channel (USSD/SMS/voice)
to retrieve their case status weeks later on a feature phone.
"""
from __future__ import annotations

from eraya.adapters import IPFSAdapter
from eraya.schemas.incident import AuditLog, AgentRole, Incident, IncidentStatus
from eraya import config
from .base import BaseAgent


class Chronicler(BaseAgent):
    role = AgentRole.CHRONICLER

    def __init__(self):
        self._ipfs = IPFSAdapter()

    async def process(self, incident: Incident):
        # Build timeline payload
        timeline = {
            "incident_id": incident.incident_id,
            "categories": incident.categories,
            "severity": incident.severity,
            "language": incident.language_code,
            "channel": incident.channel,
            "intent": incident.intent_summary,
            "location": incident.location.model_dump() if incident.location else None,
            "nearest_hospital": incident.nearest_hospital.model_dump() if incident.nearest_hospital else None,
            "nearest_police": incident.nearest_police.model_dump() if incident.nearest_police else None,
            "nearest_lok_adalat": incident.nearest_lok_adalat.model_dump() if incident.nearest_lok_adalat else None,
            "fir_draft_url": incident.fir_draft_url,
            "recovery_code": incident.recovery_code,
            "status": incident.status,
        }

        # Encrypt PII fields before storing
        pii = {
            "session_phone_hash": incident.session_phone_hash,
            "raw_input": incident.raw_input,
            "cell_tower_id": incident.cell_tower_id,
        }
        from eraya.adapters.ipfs_adapter import encrypt_payload
        incident.encrypted_pii_hex = encrypt_payload(pii, config.ERAYA_PUBLIC_KEY_B64)

        # Upload to IPFS
        result = await self._ipfs.upload(incident.incident_id, timeline)
        if result.success:
            incident.ipfs_cid = result.data.get("cid")

        incident.status = IncidentStatus.LOGGED
        return incident, "logged_to_ipfs", {
            "ipfs_cid": incident.ipfs_cid,
            "recovery_code": incident.recovery_code,
            "gateway_url": result.data.get("gateway_url"),
        }
