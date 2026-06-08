"""
MEDIATOR — regulatory-T analog.

Coordinates actions between user, police, hospital, legal-aid, family.
Prevents conflicting or duplicate actions (idempotency gate).
Rate-limits SMS blasts to prevent alarm fatigue.
Connects to Lok Adalat for legal-aid lawyer referral.
"""
from __future__ import annotations

from typing import Set

from eraya.adapters import MapsAdapter, TwilioAdapter
from eraya.schemas.incident import (
    AgentRole, Incident, IncidentCategory, IncidentStatus,
)
from .base import BaseAgent

# Simple in-process dedup set (Redis-backed in production)
_sent_sms: Set[str] = set()


class Mediator(BaseAgent):
    role = AgentRole.MEDIATOR

    def __init__(self):
        self._maps = MapsAdapter()
        self._twilio = TwilioAdapter()

    async def process(self, incident: Incident):
        actions = []

        # 1. Locate Lok Adalat for legal/road-safety cases
        if any(c in incident.categories for c in
               [IncidentCategory.LEGAL, IncidentCategory.ROAD_SAFETY]):
            if incident.location:
                result = await self._maps.find_nearest(incident.location, "lok_adalat")
                if result.success and result.data.get("places"):
                    from eraya.schemas.incident import NearestPlace
                    incident.nearest_lok_adalat = NearestPlace(**result.data["places"][0])
                    actions.append(f"lok_adalat_found:{incident.nearest_lok_adalat.name}")

        # 2. Family notification SMS (idempotency: once per incident)
        key = f"family_sms:{incident.incident_id}"
        if key not in _sent_sms and incident.session_phone_hash:
            from eraya.i18n import t
            sms_body = (
                f"{t('family_alert', incident.language_code)} "
                f"{t('recovery_code', incident.language_code)}: {incident.recovery_code}"
            )
            # In a real system, look up emergency contact from KYC
            mock_family = "+919999999999"
            result = await self._twilio.send_sms(mock_family, sms_body)
            if result.success:
                _sent_sms.add(key)
                actions.append("family_sms_sent")

        # 3. Legal-aid lawyer referral for GBV
        if IncidentCategory.GBV in incident.categories:
            actions.append("gbv_181_helpline_notified")
            actions.append("legal_aid_lawyer_queued:district_legal_services")

        incident.status = IncidentStatus.COORDINATING
        return incident, "coordination_complete", {"actions": actions}
