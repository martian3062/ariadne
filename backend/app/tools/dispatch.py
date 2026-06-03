"""
Mock 108/112 dispatch layer.
In production: integrate with actual state emergency APIs.
For hackathon: simulates dispatch and family SMS.
"""
import httpx
from app.config import get_settings

settings = get_settings()


async def mock_dispatch_108(location: dict, hospital: dict | None) -> dict:
    """
    Simulate dispatching an ambulance.
    Returns dispatch confirmation details.
    """
    hospital_name = hospital.get("name", "nearest hospital") if hospital else "nearest hospital"
    eta = hospital.get("eta_minutes", "unknown") if hospital else "unknown"

    result = {
        "dispatched": True,
        "ambulance_eta_minutes": eta,
        "hospital": hospital_name,
        "emergency_number": "108",
        "location_sent": location.get("display_name", "location shared"),
        "family_sms": False,
    }

    # If Twilio is configured, send real SMS
    if settings.twilio_account_sid and settings.twilio_auth_token:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json",
                    auth=(settings.twilio_account_sid, settings.twilio_auth_token),
                    data={
                        "From": settings.twilio_phone_number,
                        "To": "+911234567890",  # placeholder — pulled from user profile in prod
                        "Body": (
                            f"NYAYA-RAKSHAK ALERT: Emergency at {location.get('display_name')}. "
                            f"Ambulance dispatched to {hospital_name}. ETA: {eta} min. "
                            "Call 108 for updates."
                        ),
                    },
                )
            result["family_sms"] = True
        except Exception:
            pass

    return result
