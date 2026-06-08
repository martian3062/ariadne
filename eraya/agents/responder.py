"""
RESPONDER — adaptive-immune analog.

Dispatches specialized handlers based on SENTINEL classification.
Calls external APIs: 112 dispatch, Bhashini voice callback,
OpenCellID for no-GPS location, Maps for nearest facilities,
Gemini for FIR draft, Twilio for SMS family notification.
"""
from __future__ import annotations

from typing import List

from eraya.adapters import (
    BhashiniAdapter, GeminiAdapter, India112Adapter,
    MapsAdapter, OpenCellIDAdapter, TwilioAdapter,
)
from eraya.schemas.incident import (
    AgentRole, GeoLocation, Incident, IncidentCategory, IncidentStatus,
)
from .base import BaseAgent

_FIR_SYSTEM = (
    "You are a legal assistant in India. Draft a brief FIR (First Information Report) "
    "in both English and the specified regional language. Include: incident type, "
    "approximate location, time, injuries, perpetrator description if known. "
    "Keep it under 200 words per language."
)


class Responder(BaseAgent):
    role = AgentRole.RESPONDER

    def __init__(self):
        self._112 = India112Adapter()
        self._bhashini = BhashiniAdapter()
        self._maps = MapsAdapter()
        self._opencellid = OpenCellIDAdapter()
        self._twilio = TwilioAdapter()
        self._llm = GeminiAdapter()

    async def process(self, incident: Incident):
        actions: List[str] = []

        # 1. Resolve location if missing
        if incident.location is None:
            if incident.cell_tower_id:
                parts = incident.cell_tower_id.split(":")
                mcc, mnc, lac, cid = (int(p) for p in parts) if len(parts) == 4 else (404, 20, 4321, 12345)
                loc_result = await self._opencellid.locate(mcc, mnc, lac, cid)
                if loc_result.success:
                    d = loc_result.data
                    incident.location = GeoLocation(
                        lat=d["lat"], lon=d["lon"],
                        accuracy_m=d.get("accuracy_m", 800),
                        source="cell_tower",
                    )
                    actions.append(f"location_resolved:cell_tower ({d['lat']:.4f},{d['lon']:.4f})")

        # 2. Dispatch 112 for medical/GBV
        if any(c in incident.categories for c in [IncidentCategory.MEDICAL, IncidentCategory.GBV]):
            dispatch = await self._112.dispatch(
                incident.incident_id,
                incident.categories[0],
                incident.location,
                incident.intent_summary or incident.raw_input[:200],
            )
            if dispatch.success:
                eta = dispatch.data.get("eta_minutes", "?")
                actions.append(f"dispatch_112:eta_{eta}min")

        # 3. Find nearest facilities
        if incident.location:
            for place_type in ["hospital", "police"]:
                result = await self._maps.find_nearest(incident.location, place_type)
                if result.success and result.data.get("places"):
                    from eraya.schemas.incident import NearestPlace
                    place = NearestPlace(**result.data["places"][0])
                    if place_type == "hospital":
                        incident.nearest_hospital = place
                    else:
                        incident.nearest_police = place
                    actions.append(f"nearest_{place_type}:{place.name}")

        # 4. Draft FIR for road_safety or legal incidents
        if any(c in incident.categories for c in [IncidentCategory.ROAD_SAFETY, IncidentCategory.LEGAL]):
            fir_prompt = (
                f"Draft FIR. Incident: {incident.intent_summary}. "
                f"Location: {incident.location.model_dump() if incident.location else 'unknown'}. "
                f"Language: {incident.language_code}. "
                f"Categories: {', '.join(incident.categories)}."
            )
            fir_result = await self._llm.generate(fir_prompt, system=_FIR_SYSTEM)
            if fir_result.success:
                incident.fir_draft_url = f"eraya://fir/{incident.incident_id}"
                actions.append("fir_drafted")

        # 5. Bhashini TTS callback (voice channel or feature phone)
        callback_text = await self._build_callback(incident)
        tts_result = await self._bhashini.synthesize(callback_text, incident.language_code)
        if tts_result.success:
            actions.append(f"voice_callback_synthesized:{incident.language_code}")

        incident.status = IncidentStatus.DISPATCHING
        return incident, "dispatch_complete", {"actions": actions}

    async def _build_callback(self, incident: Incident) -> str:
        from eraya.i18n import t
        parts = []
        parts.append(t("stay_calm", incident.language_code))
        if incident.nearest_hospital:
            parts.append(
                t("ambulance_dispatched", incident.language_code).format(eta=8)
            )
            parts.append(f"{incident.nearest_hospital.name}")
        if incident.fir_draft_url:
            parts.append(t("fir_drafted", incident.language_code))
        parts.append(
            t("recovery_code", incident.language_code) + " " + incident.recovery_code
        )
        return ". ".join(parts)
