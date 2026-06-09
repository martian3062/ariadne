"""
ERAYA — Pydantic v2 schemas.

All IDs are UUIDs. PII is encrypted before persistence.
recovery_code lets a user retrieve their incident with only a feature phone.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone
from enum import IntEnum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ── Enumerations ─────────────────────────────────────────────────────────────

class IncidentCategory(str):
    MEDICAL        = "medical"
    LEGAL          = "legal"
    ROAD_SAFETY    = "road_safety"
    GBV            = "gbv"                  # gender-based violence
    FINANCIAL_FRAUD = "financial_fraud"


class IncidentSeverity(IntEnum):
    """1 = minor nuisance, 5 = life-threatening."""
    CRITICAL    = 5
    HIGH        = 4
    MEDIUM      = 3
    LOW         = 2
    INFORMATIONAL = 1


class IncidentStatus(str):
    RECEIVED       = "received"
    TRIAGED        = "triaged"
    DISPATCHING    = "dispatching"
    COORDINATING   = "coordinating"
    LOGGED         = "logged"
    CLOSED         = "closed"


class DeliveryChannel(str):
    USSD      = "ussd"
    SMS       = "sms"
    WHATSAPP  = "whatsapp"
    VOICE     = "voice"
    PWA       = "pwa"


class AgentRole(str):
    SENTINEL   = "sentinel"
    RESPONDER  = "responder"
    MEDIATOR   = "mediator"
    CHRONICLER = "chronicler"


# ── Sub-models ────────────────────────────────────────────────────────────────

class GeoLocation(BaseModel):
    lat: float
    lon: float
    accuracy_m: Optional[float] = None
    source: str = "gps"                     # gps | cell_tower | user_stated | nominatim


class NearestPlace(BaseModel):
    name: str
    address: str
    phone: Optional[str] = None
    distance_km: Optional[float] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    place_type: str                          # hospital | police | lok_adalat | shelter


# ── Core models ───────────────────────────────────────────────────────────────

class Incident(BaseModel):
    incident_id: str = Field(default_factory=lambda: secrets.token_hex(8))
    recovery_code: str = Field(
        default_factory=lambda: secrets.token_urlsafe(6).upper()[:8]
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Channel metadata
    channel: str = DeliveryChannel.USSD
    session_phone_hash: Optional[str] = None    # SHA-256 of phone; never plain
    cell_tower_id: Optional[str] = None

    # Raw input
    raw_input: str = ""
    language_code: str = "en"                   # BCP-47

    # Classification (set by Sentinel)
    categories: List[str] = Field(default_factory=list)
    severity: int = IncidentSeverity.MEDIUM
    intent_summary: Optional[str] = None

    # Location (resolved by Responder)
    location: Optional[GeoLocation] = None
    nearest_hospital: Optional[NearestPlace] = None
    nearest_police: Optional[NearestPlace] = None
    nearest_lok_adalat: Optional[NearestPlace] = None

    # Encrypted PII blob (libsodium sealed box bytes, hex-encoded)
    encrypted_pii_hex: Optional[str] = None

    # Status
    status: str = IncidentStatus.RECEIVED
    ipfs_cid: Optional[str] = None
    fir_draft_url: Optional[str] = None

    @field_validator("session_phone_hash", mode="before")
    @classmethod
    def hash_phone(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.startswith("sha256:"):
            return "sha256:" + hashlib.sha256(v.encode()).hexdigest()
        return v


class AgentMessage(BaseModel):
    agent: str
    incident_id: str
    action: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: float = 0.0
    success: bool = True
    error: Optional[str] = None


class ExternalAction(BaseModel):
    adapter: str
    method: str
    mock: bool = True
    result: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: float = 0.0


class AuditLog(BaseModel):
    incident_id: str
    recovery_code: str
    agent_messages: List[AgentMessage] = Field(default_factory=list)
    external_actions: List[ExternalAction] = Field(default_factory=list)
    ipfs_cid: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ── API request / response ────────────────────────────────────────────────────

class IncidentRequest(BaseModel):
    channel: str = DeliveryChannel.PWA
    raw_input: str
    language_code: str = "en"
    session_phone: Optional[str] = None         # will be hashed server-side
    cell_tower_id: Optional[str] = None
    location: Optional[GeoLocation] = None
    audio_b64: Optional[str] = None             # base64 audio for voice channel


class IncidentResponse(BaseModel):
    incident_id: str
    recovery_code: str
    status: str
    severity: int
    categories: List[str]
    language_code: str
    response_text: str                           # translated, human-readable
    actions_taken: List[str] = Field(default_factory=list)
    nearest_hospital: Optional[NearestPlace] = None
    nearest_police: Optional[NearestPlace] = None
    fir_draft_url: Optional[str] = None
    ipfs_cid: Optional[str] = None
    audit_log_summary: List[str] = Field(default_factory=list)
    processing_ms: float = 0.0
