"""Send WhatsApp messages via Meta Cloud API."""
import httpx
import structlog
from app.config import get_settings

log = structlog.get_logger()
settings = get_settings()

WHATSAPP_API_URL = "https://graph.facebook.com/v21.0/{phone_number_id}/messages"


async def send_whatsapp_message(to: str, text: str) -> bool:
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        log.warning("whatsapp_not_configured", to=to)
        return False

    url = WHATSAPP_API_URL.format(phone_number_id=settings.whatsapp_phone_number_id)
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text[:4096]},  # WhatsApp message length limit
    }

    async with httpx.AsyncClient(timeout=10) as client:
        try:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            log.info("whatsapp_message_sent", to=to)
            return True
        except httpx.HTTPStatusError as e:
            log.error("whatsapp_send_failed", to=to, status=e.response.status_code)
            return False
