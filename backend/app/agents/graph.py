"""
LangGraph main workflow. One graph handles both RAKSHAK (emergency) and NYAYA (legal) modes
with cross-mode handoff between them.
"""
from typing import Annotated, Any
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages

from app.agents.classifier import classify_intent
from app.language.detect import detect_language
from app.language.sarvam import sarvam_translate_to_english, sarvam_translate_from_english


# ── Graph State ────────────────────────────────────────────────────────────────

class GraphState(TypedDict):
    # Input
    raw_message: str
    user_id: str
    channel: str
    session_id: str

    # Language
    detected_language: str
    translated_message: str

    # Classification
    mode: str           # emergency | legal | handoff | unknown
    urgency: str        # critical | high | medium | low
    incident_entities: dict
    legal_entities: dict
    missing_info: list[str]
    deterministic_emergency: bool

    # Conversation
    history: Annotated[list, add_messages]
    incident_id: str | None
    stabilized: bool

    # Response assembly
    response_text: str      # English intermediate
    response_final: str     # User's language
    actions_taken: list[str]
    citations: list[dict]


# ── Node implementations ───────────────────────────────────────────────────────

async def node_detect_language(state: GraphState) -> dict[str, Any]:
    lang = await detect_language(state["raw_message"])
    return {"detected_language": lang}


async def node_translate_input(state: GraphState) -> dict[str, Any]:
    lang = state["detected_language"]
    if lang == "en":
        return {"translated_message": state["raw_message"]}
    translated = await sarvam_translate_to_english(state["raw_message"], source_lang=lang)
    return {"translated_message": translated}


async def node_classify(state: GraphState) -> dict[str, Any]:
    history_texts = [m.get("content", "") for m in state.get("history", [])[-4:]]
    result = await classify_intent(state["translated_message"], history_texts)
    return {
        "mode": result.mode,
        "urgency": result.urgency,
        "incident_entities": result.incident_entities.model_dump(),
        "legal_entities": result.legal_entities.model_dump(),
        "missing_info": result.missing_info,
        "deterministic_emergency": result.deterministic_emergency,
    }


async def node_rakshak(state: GraphState) -> dict[str, Any]:
    from app.agents.rakshak.agent import run_rakshak
    response, actions, incident_id = await run_rakshak(state)
    return {
        "response_text": response,
        "actions_taken": actions,
        "incident_id": incident_id or state.get("incident_id"),
    }


async def node_nyaya(state: GraphState) -> dict[str, Any]:
    from app.agents.nyaya.agent import run_nyaya
    response, citations = await run_nyaya(state)
    return {
        "response_text": response,
        "citations": citations,
    }


async def node_check_handoff(state: GraphState) -> dict[str, Any]:
    """After RAKSHAK responds, check if user is stabilized and offer legal next-steps."""
    stabilized_signals = ["ambulance came", "in hospital", "he's safe", "she's safe", "now what"]
    msg_lower = state["translated_message"].lower()
    stabilized = any(sig in msg_lower for sig in stabilized_signals)
    return {"stabilized": stabilized}


async def node_translate_output(state: GraphState) -> dict[str, Any]:
    lang = state["detected_language"]
    if lang == "en":
        return {"response_final": state["response_text"]}
    translated = await sarvam_translate_from_english(state["response_text"], target_lang=lang)
    return {"response_final": translated}


# ── Routing ────────────────────────────────────────────────────────────────────

def route_by_mode(state: GraphState) -> str:
    mode = state["mode"]
    if mode in ("emergency",):
        return "rakshak"
    if mode in ("legal", "handoff"):
        return "nyaya"
    # unknown → default to emergency for safety
    return "rakshak"


# ── Build Graph ────────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    g = StateGraph(GraphState)

    g.add_node("detect_language", node_detect_language)
    g.add_node("translate_input", node_translate_input)
    g.add_node("classify", node_classify)
    g.add_node("rakshak", node_rakshak)
    g.add_node("check_handoff", node_check_handoff)
    g.add_node("nyaya", node_nyaya)
    g.add_node("translate_output", node_translate_output)

    g.add_edge(START, "detect_language")
    g.add_edge("detect_language", "translate_input")
    g.add_edge("translate_input", "classify")
    g.add_conditional_edges("classify", route_by_mode, {"rakshak": "rakshak", "nyaya": "nyaya"})
    g.add_edge("rakshak", "check_handoff")
    g.add_edge("check_handoff", "translate_output")
    g.add_edge("nyaya", "translate_output")
    g.add_edge("translate_output", END)

    return g.compile()


# Singleton compiled graph
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


async def process_message(
    raw_message: str,
    user_id: str,
    channel: str = "web",
    session_id: str | None = None,
    history: list | None = None,
) -> dict[str, Any]:
    import uuid
    graph = get_graph()
    initial_state: GraphState = {
        "raw_message": raw_message,
        "user_id": user_id,
        "channel": channel,
        "session_id": session_id or str(uuid.uuid4()),
        "detected_language": "en",
        "translated_message": "",
        "mode": "unknown",
        "urgency": "medium",
        "incident_entities": {},
        "legal_entities": {},
        "missing_info": [],
        "deterministic_emergency": False,
        "history": history or [],
        "incident_id": None,
        "stabilized": False,
        "response_text": "",
        "response_final": "",
        "actions_taken": [],
        "citations": [],
    }
    result = await graph.ainvoke(initial_state)
    return result
