"""Base agent class — all four archetypes extend this."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from eraya.schemas.incident import AgentMessage, AgentRole, Incident


class BaseAgent(ABC):
    role: str = AgentRole.SENTINEL

    async def run(self, incident: Incident) -> tuple[Incident, AgentMessage]:
        t0 = time.perf_counter()
        incident, action, payload = await self.process(incident)
        latency_ms = (time.perf_counter() - t0) * 1000
        msg = AgentMessage(
            agent=self.role,
            incident_id=incident.incident_id,
            action=action,
            payload=payload,
            timestamp=datetime.now(timezone.utc),
            latency_ms=latency_ms,
        )
        return incident, msg

    @abstractmethod
    async def process(self, incident: Incident) -> tuple[Incident, str, dict]:
        """Return (updated_incident, action_name, payload_dict)."""
