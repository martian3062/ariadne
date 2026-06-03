"""
RAKSHAK agent — emergency mode.
Handles: location resolution, hospital routing, first-aid guidance, dispatch.
"""
from typing import Any
from groq import AsyncGroq
from app.config import get_settings
from app.geo.geocoding import geocode_location
from app.geo.routing import find_nearest_hospital
from app.tools.first_aid import get_first_aid_steps
from app.tools.dispatch import mock_dispatch_108

settings = get_settings()
groq_client = AsyncGroq(api_key=settings.groq_api_key)

RAKSHAK_SYSTEM = """\
You are RAKSHAK, the emergency response mode of NYAYA-RAKSHAK.
Your ONLY job is to keep people alive in the next 60 minutes.

You respond with:
1. Confirmation that help is coming (ambulance ETA, hospital)
2. Immediate first-aid steps — numbered, simple, action-first
3. What NOT to do (e.g., don't move neck)
4. Family/police notification status

Rules:
- Be calm, not clinical. Short sentences. Active verbs.
- Never say "I cannot help". If location is missing, ask ONLY for location.
- If you don't know something, give best available guidance anyway.
- Respond in English — translation layer handles the user's language.
"""


async def run_rakshak(state: dict[str, Any]) -> tuple[str, list[str], str | None]:
    """Returns (response_text, actions_taken, incident_id)."""
    actions: list[str] = []
    incident_id = state.get("incident_id")

    entities = state.get("incident_entities", {})
    location_raw = entities.get("location_raw")
    injuries = entities.get("injuries", [])
    urgency = state.get("urgency", "high")

    # Geocode location
    location_data = None
    hospital_info = None
    if location_raw:
        try:
            location_data = await geocode_location(location_raw)
        except Exception:
            pass

    # Find nearest hospital + ambulance ETA
    if location_data:
        try:
            hospital_info = await find_nearest_hospital(location_data["lat"], location_data["lng"])
            actions.append(f"hospital_located:{hospital_info.get('name', 'nearest')}")
        except Exception:
            pass

    # First-aid steps
    first_aid = get_first_aid_steps(injuries, urgency)

    # Dispatch mock
    if location_data and urgency in ("critical", "high"):
        dispatch_result = await mock_dispatch_108(location_data, hospital_info)
        actions.append("dispatch_108_sent")
        if dispatch_result.get("family_sms"):
            actions.append("family_sms_sent")

    # Build context for LLM response generation
    context_parts = []
    if hospital_info:
        context_parts.append(
            f"Nearest trauma center: {hospital_info['name']} — "
            f"{hospital_info.get('distance_km', '?')} km, "
            f"ETA ~{hospital_info.get('eta_minutes', '?')} min"
        )
    if first_aid:
        context_parts.append(f"First-aid steps for {', '.join(injuries) or 'trauma'}:\n" + "\n".join(first_aid))
    context_parts.append(f"108 dispatch: {'sent' if 'dispatch_108_sent' in actions else 'pending — need exact location'}")
    if not location_raw:
        context_parts.append("MISSING: user has not given location. Ask ONLY for their exact location.")

    messages = [
        {"role": "system", "content": RAKSHAK_SYSTEM},
        {
            "role": "user",
            "content": (
                f"User message: {state['translated_message']}\n\n"
                f"Context:\n" + "\n".join(context_parts)
            ),
        },
    ]

    # Add recent history
    for h in state.get("history", [])[-4:]:
        if isinstance(h, dict):
            messages.insert(-1, {"role": h.get("role", "user"), "content": h.get("content", "")})

    chat = await groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=600,
        temperature=0.3,
    )
    response = chat.choices[0].message.content

    return response, actions, incident_id
