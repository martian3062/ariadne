"""
Gemini adapter — free tier (Gemini 1.5 Flash) as LLM backbone.
Groq Llama-3.3-70B is the primary; this is the fallback / second opinion.

Both use identical async interface so Sentinel can swap between them.
Mock mode returns deterministic classification strings.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

import httpx

from .base import BaseAdapter, AdapterResult
from eraya import config

_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
_GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent?key={key}"
)

_MOCK_CLASSIFICATION = {
    "categories": ["medical", "road_safety"],
    "severity": 4,
    "intent_summary": "Hit-and-run road accident. Victim conscious but injured. No GPS. Punjabi speaker.",
    "language_code": "pa",
    "recommended_actions": ["dispatch_ambulance", "notify_police", "open_cell_id_locate", "draft_fir"],
}


class GeminiAdapter(BaseAdapter):
    """Groq primary → Gemini fallback for incident classification."""

    async def classify_incident(
        self, raw_input: str, language_code: str = "en"
    ) -> AdapterResult:
        if self.mock:
            return AdapterResult(
                success=True, data=_MOCK_CLASSIFICATION, mock=True
            )
        if config.GROQ_API_KEY:
            return await self._timed_async(self._groq_classify(raw_input, language_code))
        if config.GEMINI_API_KEY:
            return await self._timed_async(self._gemini_classify(raw_input, language_code))
        return AdapterResult(success=True, data=_MOCK_CLASSIFICATION, mock=True)

    async def generate(self, prompt: str, system: str = "") -> AdapterResult:
        """Generic text generation — used by RESPONDER to draft FIR text."""
        if self.mock:
            return AdapterResult(
                success=True,
                data={"text": f"[MOCK DRAFT] {prompt[:120]}..."},
                mock=True,
            )
        if config.GROQ_API_KEY:
            return await self._timed_async(self._groq_generate(prompt, system))
        if config.GEMINI_API_KEY:
            return await self._timed_async(self._gemini_generate(prompt, system))
        return AdapterResult(success=True, data={"text": f"[MOCK] {prompt[:80]}"}, mock=True)

    async def _groq_classify(self, text: str, lang: str) -> AdapterResult:
        system = (
            "You are an emergency triage AI for India. "
            "Classify the incident. Respond with JSON only: "
            "{categories: [...], severity: 1-5, intent_summary: str, "
            "language_code: str, recommended_actions: [...]}. "
            "Categories: medical, legal, road_safety, gbv, financial_fraud."
        )
        payload = {
            "model": config.LLM_MODEL_GROQ,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": f"[Language: {lang}] {text}"},
            ],
            "temperature": 0.1,
            "max_tokens": 300,
        }
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                _GROQ_URL,
                json=payload,
                headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
            )
            r.raise_for_status()
            raw = r.json()["choices"][0]["message"]["content"]
            return AdapterResult(success=True, data=self._parse_json(raw))

    async def _groq_generate(self, prompt: str, system: str) -> AdapterResult:
        payload = {
            "model": config.LLM_MODEL_GROQ,
            "messages": [
                *([ {"role": "system", "content": system}] if system else []),
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 800,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(
                _GROQ_URL, json=payload,
                headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            return AdapterResult(success=True, data={"text": text})

    async def _gemini_classify(self, text: str, lang: str) -> AdapterResult:
        url = _GEMINI_URL.format(model=config.LLM_MODEL_GEMINI, key=config.GEMINI_API_KEY)
        prompt = (
            f"Classify this emergency incident. Language: {lang}. "
            "Respond JSON only: {categories, severity 1-5, intent_summary, recommended_actions}. "
            f"Incident: {text}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return AdapterResult(success=True, data=self._parse_json(raw))

    async def _gemini_generate(self, prompt: str, system: str) -> AdapterResult:
        full = f"{system}\n\n{prompt}" if system else prompt
        url = _GEMINI_URL.format(model=config.LLM_MODEL_GEMINI, key=config.GEMINI_API_KEY)
        payload = {"contents": [{"parts": [{"text": full}]}]}
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return AdapterResult(success=True, data={"text": text})

    @staticmethod
    def _parse_json(raw: str) -> Dict[str, Any]:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except Exception:
                pass
        return _MOCK_CLASSIFICATION
