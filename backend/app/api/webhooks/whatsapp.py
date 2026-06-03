"""
WhatsApp Cloud API webhook — verify + receive messages.
Meta sends a GET for verification and POST for each message.
"""
import hashlib
import hmac
import structlog
from fastapi import APIRouter, Request, Response, HTTPException, Query
from app.config import get_settings
from app.agents.graph import process_message
from app.channels.whatsapp import send_whatsapp_message

log = structlog.get_logger()
settings = get_settings()
router = APIRouter()

# Session history store — in production, use Redis
_session_history: dict[str, list] = {}


@router.get("/whatsapp")
async def whatsapp_verify(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
):
    """Meta webhook verification handshake."""
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        log.info("whatsapp_webhook_verified")
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/whatsapp")
async def whatsapp_receive(request: Request):
    """Receive and process incoming WhatsApp messages."""
    body_bytes = await request.body()

    # Verify signature if access token set
    if settings.whatsapp_access_token:
        sig = request.headers.get("X-Hub-Signature-256", "")
        expected = "sha256=" + hmac.new(
            settings.whatsapp_access_token.encode(),
            body_bytes,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                await _handle_message(message)

    return {"status": "ok"}


async def _handle_message(message: dict):
    msg_type = message.get("type")
    from_number = message.get("from", "")

    if msg_type == "text":
        text = message.get("text", {}).get("body", "")
    elif msg_type == "audio":
        # TODO: download audio, run Sarvam STT
        text = "[Voice message — STT coming in Week 2]"
    else:
        return

    if not text:
        return

    log.info("whatsapp_message_received", from_=from_number, preview=text[:50])

    history = _session_history.get(from_number, [])
    result = await process_message(
        raw_message=text,
        user_id=from_number,
        channel="whatsapp",
        history=history,
    )

    response_text = result.get("response_final") or result.get("response_text", "")
    if not response_text:
        response_text = "I'm sorry, I could not process that. Please try again."

    # Update session history
    history.append({"role": "user", "content": text})
    history.append({"role": "assistant", "content": response_text})
    _session_history[from_number] = history[-20:]  # keep last 10 turns

    await send_whatsapp_message(to=from_number, text=response_text)
