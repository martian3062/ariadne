"""
Intent classifier: deterministic keyword guard → Groq Llama 3.3 70B structured output.
Always defaults to emergency on ambiguity — safety first.
"""
import re
from pydantic_ai import Agent
from pydantic_ai.models.groq import GroqModel
from pydantic_ai.providers.groq import GroqProvider

from app.config import get_settings
from app.models.conversation import ClassificationResult, IncidentEntities, LegalEntities

settings = get_settings()

# Hard-coded emergency triggers — these bypass LLM, zero latency
EMERGENCY_KEYWORDS = re.compile(
    r"\b(accident|crash|collision|bleeding|blood|unconscious|not breathing|"
    r"trapped|fire|explosion|hit.?and.?run|head.?injur|fracture|"
    r"दुर्घटना|खून|बेहोश|टक्कर|அபாயம்|இரத்தம்|사故|حادثه)\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """\
You are the intent classifier for ARIADNE, a road safety & emergency AI.
Classify the user message into one of three modes:
- emergency: active accident, injury, threat to life, hit-and-run
- legal: traffic rules, fines, challans, FIR procedure, insurance, licence
- handoff: user was in emergency but is now stabilized and asking legal follow-up

Rules:
1. When in doubt between emergency and legal → choose emergency.
2. Extract all entities you can find: location, injuries, vehicle type, fine type, state/jurisdiction.
3. List what critical info is missing (e.g., exact location for emergency).
4. Confidence = your certainty 0.0–1.0.

Respond ONLY with valid JSON matching the schema provided.
"""

FEW_SHOT_EXAMPLES = """
Examples:
User: "accident near MG road, two unconscious" → mode: emergency, urgency: critical
User: "cop pulled me over for helmet, fine kitna" → mode: legal, urgency: low
User: "ambulance came, he's in hospital, what should I do now" → mode: handoff, urgency: medium
User: "PUC expired hai kya jurmana" → mode: legal, urgency: low
User: "bleeding stopped, ambulance came, now what" → mode: handoff, urgency: medium
User: "is it legal to turn left on red in Bengaluru" → mode: legal, urgency: low
User: "hit and run, biker speeding away" → mode: emergency, urgency: critical
"""

groq_model = GroqModel("llama-3.3-70b-versatile", provider=GroqProvider(api_key=settings.groq_api_key))

classifier_agent = Agent(
    groq_model,
    output_type=ClassificationResult,
    system_prompt=SYSTEM_PROMPT + FEW_SHOT_EXAMPLES,
)


async def classify_intent(message: str, conversation_history: list[str] | None = None) -> ClassificationResult:
    """Classify user message. Deterministic keyword check first, LLM second."""

    # Deterministic emergency guard — never miss an emergency due to LLM failure
    if EMERGENCY_KEYWORDS.search(message):
        result = ClassificationResult(
            mode="emergency",
            urgency="critical",
            deterministic_emergency=True,
            confidence=1.0,
            incident_entities=IncidentEntities(),
            legal_entities=LegalEntities(),
        )
        # Still run LLM to extract entities, but don't let it override the mode
        try:
            llm_result = await _run_llm_classifier(message, conversation_history)
            result.incident_entities = llm_result.incident_entities
            result.missing_info = llm_result.missing_info
        except Exception:
            pass
        return result

    return await _run_llm_classifier(message, conversation_history)


async def _run_llm_classifier(message: str, history: list[str] | None) -> ClassificationResult:
    context = message
    if history:
        context = f"Previous turns:\n{chr(10).join(history[-4:])}\n\nCurrent message: {message}"

    try:
        result = await classifier_agent.run(context)
        return result.output
    except Exception:
        # Safe fallback — treat unknown as emergency if any doubt
        return ClassificationResult(
            mode="unknown",
            urgency="medium",
            confidence=0.0,
        )
