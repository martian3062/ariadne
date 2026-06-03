from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
import uuid


class Message(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    language: str = "en"


class IncidentEntities(BaseModel):
    location_raw: str | None = None
    location_resolved: dict | None = None  # {lat, lng, display_name}
    injuries: list[str] = []
    vehicle_type: str | None = None
    involved_parties: int | None = None
    is_hit_and_run: bool = False


class LegalEntities(BaseModel):
    fine_type: str | None = None
    jurisdiction_state: str | None = None
    jurisdiction_country: str = "India"
    law_section: str | None = None
    vehicle_type: str | None = None


class ClassificationResult(BaseModel):
    mode: Literal["emergency", "legal", "handoff", "unknown"]
    urgency: Literal["critical", "high", "medium", "low"] = "medium"
    incident_entities: IncidentEntities = Field(default_factory=IncidentEntities)
    legal_entities: LegalEntities = Field(default_factory=LegalEntities)
    missing_info: list[str] = []
    confidence: float = 0.0
    deterministic_emergency: bool = False  # triggered by keyword, not LLM


class AgentState(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    channel: Literal["whatsapp", "sms", "web", "voice", "ussd"] = "web"

    raw_message: str
    detected_language: str = "en"
    translated_message: str = ""

    classification: ClassificationResult | None = None
    stabilized: bool = False
    incident_id: str | None = None

    history: list[Message] = []
    response_text: str = ""
    response_language: str = "en"
    actions_taken: list[str] = []
    citations: list[dict] = []

    class Config:
        arbitrary_types_allowed = True
