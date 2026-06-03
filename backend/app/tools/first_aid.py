"""
First-aid step lookup — rule-based from WHO/AHA corpus.
Used to inject into RAKSHAK prompt before LLM generation.
"""

FIRST_AID_LIBRARY: dict[str, list[str]] = {
    "head_injury": [
        "Keep the person still — do NOT move the head or neck",
        "Check breathing every 2 minutes",
        "If unconscious but breathing, place in recovery position (log-roll with neck straight)",
        "Apply gentle pressure to scalp wounds with a clean cloth — do NOT remove embedded objects",
        "Do NOT give food, water, or medication",
    ],
    "bleeding": [
        "Apply firm, continuous pressure with a clean cloth for at least 10 minutes",
        "Do NOT remove the cloth — add more on top if soaked through",
        "Elevate the limb above heart level if it is an arm or leg",
        "For arterial bleeding (bright red, pulsing): apply tourniquet 5 cm above wound",
        "Keep the person warm and calm",
    ],
    "fracture": [
        "Do NOT try to straighten the limb",
        "Immobilise the limb in the position found — use stiff material as splint if available",
        "Pad the splint with soft material before tying",
        "Check circulation below the fracture (pulse, warmth, sensation) every 5 min",
        "Keep the person still until ambulance arrives",
    ],
    "unconscious": [
        "Shout and tap shoulder — check for response",
        "Open airway: tilt head back, lift chin",
        "Check breathing for 10 seconds",
        "If not breathing normally: start CPR — 30 chest compressions, 2 rescue breaths",
        "Do NOT leave person alone",
    ],
    "burns": [
        "Cool the burn with cool (not cold/ice) running water for 20 minutes",
        "Remove jewellery and tight clothing near the burn — not if stuck to skin",
        "Cover loosely with cling film or clean non-fluffy material",
        "Do NOT apply butter, toothpaste, or ice",
    ],
    "default": [
        "Keep the person calm and still",
        "Do not give food or water",
        "Call 108 immediately if not already done",
        "Stay with the person until help arrives",
    ],
}

INJURY_KEYWORD_MAP = {
    "head": "head_injury", "skull": "head_injury", "neck": "head_injury",
    "bleeding": "bleeding", "blood": "bleeding", "wound": "bleeding",
    "fracture": "fracture", "bone": "fracture", "broken": "fracture",
    "unconscious": "unconscious", "faint": "unconscious", "not breathing": "unconscious",
    "burn": "burns", "fire": "burns",
}


def get_first_aid_steps(injuries: list[str], urgency: str) -> list[str]:
    """Map injury keywords to first-aid steps from library."""
    steps: list[str] = []
    seen_categories: set[str] = set()

    for injury in injuries:
        injury_lower = injury.lower()
        for keyword, category in INJURY_KEYWORD_MAP.items():
            if keyword in injury_lower and category not in seen_categories:
                steps.extend(FIRST_AID_LIBRARY[category])
                seen_categories.add(category)
                break

    if not steps:
        steps = FIRST_AID_LIBRARY["default"]

    return steps
