"""
Twilio adapter — SMS, Voice call, WhatsApp message.
Mock mode returns plausible SIDs without any HTTP calls.
"""
from __future__ import annotations

from .base import BaseAdapter, AdapterResult
from eraya import config


class TwilioAdapter(BaseAdapter):

    MOCK_SMS_SID = "SM_MOCK_00000000000000000000000000000001"
    MOCK_CALL_SID = "CA_MOCK_00000000000000000000000000000001"

    def __init__(self, mock=None):
        super().__init__(mock)
        self._client = None
        if not self.mock:
            self._init_client()

    def _init_client(self):
        try:
            from twilio.rest import Client
            self._client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
        except ImportError:
            self.mock = True

    async def send_sms(self, to: str, body: str) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True,
                data={"sid": self.MOCK_SMS_SID, "to": to, "body_preview": body[:60]},
                mock=True,
            )
        try:
            msg = self._client.messages.create(
                body=body, from_=config.TWILIO_PHONE, to=to
            )
            return AdapterResult(success=True, data={"sid": msg.sid, "status": msg.status})
        except Exception as e:
            return AdapterResult(success=False, error=str(e))

    async def make_call(
        self, to: str, twiml_url: str, language: str = "hi-IN"
    ) -> AdapterResult:
        """Initiates an outbound IVR call with a TwiML URL."""
        if self.mock:
            return AdapterResult(
                success=True,
                data={"sid": self.MOCK_CALL_SID, "to": to, "twiml_url": twiml_url},
                mock=True,
            )
        try:
            call = self._client.calls.create(
                url=twiml_url, from_=config.TWILIO_PHONE, to=to
            )
            return AdapterResult(success=True, data={"sid": call.sid, "status": call.status})
        except Exception as e:
            return AdapterResult(success=False, error=str(e))

    async def send_whatsapp(self, to: str, body: str) -> AdapterResult:
        """Send WhatsApp message via Twilio WhatsApp sandbox or approved number."""
        if self.mock:
            return AdapterResult(
                success=True,
                data={"sid": self.MOCK_SMS_SID, "channel": "whatsapp", "to": to},
                mock=True,
            )
        try:
            msg = self._client.messages.create(
                body=body,
                from_=f"whatsapp:{config.TWILIO_PHONE}",
                to=f"whatsapp:{to}",
            )
            return AdapterResult(success=True, data={"sid": msg.sid})
        except Exception as e:
            return AdapterResult(success=False, error=str(e))
