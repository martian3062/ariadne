"""
ERAYA FastAPI application — port 8003.

Accepts incident signals from all 5 delivery channels via /v1/incident.
Returns a unified IncidentResponse with recovery code, actions taken,
nearest facilities, and audit log summary.

Run:
  cd backend
  .venv/Scripts/uvicorn eraya.app:app --host 127.0.0.1 --port 8003 --reload
"""
from __future__ import annotations

import structlog
from fastapi import FastAPI, HTTPException, APIRouter
from fastapi.middleware.cors import CORSMiddleware

from eraya import config
from eraya.orchestrator import ERAYAOrchestrator
from eraya.schemas.incident import IncidentRequest, IncidentResponse

log = structlog.get_logger()

_orchestrator = ERAYAOrchestrator()

# Expose APIRouter for integration into main app
router = APIRouter(prefix="/v1")

@router.post("/incident", response_model=IncidentResponse)
async def create_incident(req: IncidentRequest):
    """
    Main endpoint — accepts an incident from any delivery channel.

    Example (hit-and-run, Punjabi, USSD, no GPS):
    ```json
    {
      "channel": "ussd",
      "raw_input": "ਸੜक ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ",
      "language_code": "pa",
      "cell_tower_id": "404:20:4321:12345"
    }
    ```
    """
    try:
        return await _orchestrator.handle(req)
    except Exception as exc:
        log.error("incident_failed", error=str(exc))
        raise HTTPException(500, detail=f"Incident processing failed: {exc}")


@router.get("/incident/{recovery_code}")
async def get_incident(recovery_code: str):
    """Retrieve incident status by recovery code (feature-phone friendly)."""
    # In production: query PostgreSQL by recovery_code
    return {
        "recovery_code": recovery_code,
        "status": "logged",
        "message": "Case is on record. IPFS link preserved.",
    }


app = FastAPI(
    title="ERAYA — Immune-Mirrored Safety Swarm",
    description=(
        "4-archetype citizen-safety agent: SENTINEL · RESPONDER · MEDIATOR · CHRONICLER. "
        "22 Indian languages · USSD/SMS/WhatsApp/Voice/PWA · NextGenHacks 2026."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "eraya",
        "mock_mode": config.MOCK_MODE,
        "port": config.ERAYA_PORT,
    }


@app.on_event("startup")
async def startup():
    log.info("eraya_startup", port=config.ERAYA_PORT, mock_mode=config.MOCK_MODE)
