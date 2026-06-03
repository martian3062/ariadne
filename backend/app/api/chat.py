"""
Web chatbot REST + SSE endpoints (used by Next.js frontend).
"""
import uuid
from typing import AsyncGenerator
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.agents.graph import process_message

router = APIRouter()

_sessions: dict[str, list] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    language: str | None = None  # override detected language


class ChatResponse(BaseModel):
    session_id: str
    response: str
    mode: str
    urgency: str
    actions_taken: list[str]
    citations: list[dict]
    detected_language: str


@router.post("/message", response_model=ChatResponse)
async def chat_message(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    history = _sessions.get(session_id, [])

    result = await process_message(
        raw_message=req.message,
        user_id=session_id,
        channel="web",
        session_id=session_id,
        history=history,
    )

    response_text = result.get("response_final") or result.get("response_text", "")

    history.append({"role": "user", "content": req.message})
    history.append({"role": "assistant", "content": response_text})
    _sessions[session_id] = history[-20:]

    return ChatResponse(
        session_id=session_id,
        response=response_text,
        mode=result.get("mode", "unknown"),
        urgency=result.get("urgency", "medium"),
        actions_taken=result.get("actions_taken", []),
        citations=result.get("citations", []),
        detected_language=result.get("detected_language", "en"),
    )


@router.get("/session/{session_id}/history")
async def get_history(session_id: str):
    return {"session_id": session_id, "history": _sessions.get(session_id, [])}


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    _sessions.pop(session_id, None)
    return {"cleared": True}
