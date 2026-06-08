"""
ERAYA orchestrator — routes one incident through all 4 agents and returns
a unified IncidentResponse. All agent calls are sequential (each depends
on the previous), so the pipeline is async but not parallel.

Total budget: SENTINEL <2s + RESPONDER ~3s + MEDIATOR ~2s + CHRONICLER ~2s
               = ~9s worst case, ~3s in mock mode.
"""
from __future__ import annotations

import time
from typing import List

from eraya.agents import Chronicler, Mediator, Responder, Sentinel
from eraya.i18n import t
from eraya.schemas.incident import (
    AgentMessage, AuditLog, Incident, IncidentRequest, IncidentResponse,
    IncidentStatus,
)


class ERAYAOrchestrator:

    def __init__(self):
        self._sentinel = Sentinel()
        self._responder = Responder()
        self._mediator = Mediator()
        self._chronicler = Chronicler()

    async def handle(self, req: IncidentRequest) -> IncidentResponse:
        t0 = time.perf_counter()

        # Build initial incident from request
        incident = Incident(
            channel=req.channel,
            raw_input=req.raw_input,
            language_code=req.language_code,
            session_phone_hash=req.session_phone,
            cell_tower_id=req.cell_tower_id,
            location=req.location,
        )

        audit_messages: List[AgentMessage] = []

        # Pipeline: SENTINEL → RESPONDER → MEDIATOR → CHRONICLER
        for agent in [self._sentinel, self._responder, self._mediator, self._chronicler]:
            incident, msg = await agent.run(incident)
            audit_messages.append(msg)

        # Build audit log (persisted to DB in production)
        audit = AuditLog(
            incident_id=incident.incident_id,
            recovery_code=incident.recovery_code,
            agent_messages=audit_messages,
        )

        # Build human-readable response in user's language
        response_text = self._build_response_text(incident)

        elapsed_ms = (time.perf_counter() - t0) * 1000
        return IncidentResponse(
            incident_id=incident.incident_id,
            recovery_code=incident.recovery_code,
            status=incident.status,
            severity=incident.severity,
            categories=incident.categories,
            language_code=incident.language_code,
            response_text=response_text,
            actions_taken=self._collect_actions(audit_messages),
            nearest_hospital=incident.nearest_hospital,
            nearest_police=incident.nearest_police,
            fir_draft_url=incident.fir_draft_url,
            ipfs_cid=incident.ipfs_cid,
            audit_log_summary=[
                f"[{m.agent.upper()}] {m.action} ({m.latency_ms:.0f}ms)"
                for m in audit_messages
            ],
            processing_ms=round(elapsed_ms, 1),
        )

    def _build_response_text(self, incident: Incident) -> str:
        lang = incident.language_code
        lines = []
        lines.append(t("stay_calm", lang))
        if incident.nearest_hospital:
            lines.append(
                t("ambulance_dispatched", lang).format(eta=8)
                + f" → {incident.nearest_hospital.name}"
            )
        if incident.nearest_police:
            lines.append(t("police_notified", lang) + f" ({incident.nearest_police.name})")
        if incident.fir_draft_url:
            lines.append(t("fir_drafted", lang))
        lines.append(t("case_logged", lang))
        lines.append(t("recovery_code", lang) + f" {incident.recovery_code}")
        return " | ".join(lines)

    @staticmethod
    def _collect_actions(messages: List[AgentMessage]) -> List[str]:
        actions = []
        for msg in messages:
            acts = msg.payload.get("actions", [])
            if isinstance(acts, list):
                actions.extend(acts)
            elif msg.action:
                actions.append(msg.action)
        return actions
