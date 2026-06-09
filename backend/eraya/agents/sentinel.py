"""
SENTINEL — innate-immune analog.

Guarantees <2s triage by running a deterministic keyword regex first.
LLM (Groq/Gemini) called only when keyword match is ambiguous or empty.
Returns: category list, severity 1-5, language code, intent summary.
"""
from __future__ import annotations

import re
import time
from typing import Dict, List, Tuple

from eraya.adapters.gemini_adapter import GeminiAdapter
from eraya.schemas.incident import (
    AgentRole, Incident, IncidentCategory, IncidentSeverity, IncidentStatus,
)
from .base import BaseAgent

# ── Deterministic keyword guard (zero-latency) ───────────────────────────────
_PATTERNS: Dict[str, re.Pattern] = {
    IncidentCategory.MEDICAL: re.compile(
        r"\b(accident|crash|collision|bleeding|blood|unconscious|not breathing|"
        r"head.?injur|fracture|ambulance|hospital|hit.?and.?run|"
        r"दुर्घटना|खून|बेहोश|हादसा|"
        r"ਸੜਕ ਹਾਦਸਾ|ਖੂਨ|ਬੇਹੋਸ਼|ਮਾਰ ਕੇ ਭੱਜ|"
        r"அபாயம்|இரத்தம்|"
        r"রক্ত|দুর্ঘটনা)\b",
        re.IGNORECASE | re.UNICODE,
    ),
    IncidentCategory.ROAD_SAFETY: re.compile(
        r"\b(hit.?and.?run|road.?accident|traffic|challan|speeding|drunk.?driving|"
        r"ਸੜਕ|ਟੱਕਰ|दुर्घटना|यातायात|সড়ক)\b",
        re.IGNORECASE | re.UNICODE,
    ),
    IncidentCategory.LEGAL: re.compile(
        r"\b(FIR|police|arrest|legal|lawyer|court|bail|complaint|notice|"
        r"पुलिस|वकील|FIR|ਪੁਲਿਸ|আইন|আদালত)\b",
        re.IGNORECASE | re.UNICODE,
    ),
    IncidentCategory.GBV: re.compile(
        r"\b(harassment|assault|rape|domestic.?violence|stalking|molestation|"
        r"छेड़छाड़|मारपीट|181|ਛੇੜਖਾਨੀ)\b",
        re.IGNORECASE | re.UNICODE,
    ),
    IncidentCategory.FINANCIAL_FRAUD: re.compile(
        r"\b(fraud|scam|phishing|OTP|UPI.?fraud|online.?fraud|"
        r"धोखाधड़ी|ਧੋਖਾ|প্রতারণা)\b",
        re.IGNORECASE | re.UNICODE,
    ),
}

# Severity heuristics from keywords
_CRITICAL_WORDS = re.compile(
    r"\b(not breathing|unconscious|dying|बेहोश|ਬੇਹੋਸ਼|dead|fire|explosion)\b",
    re.IGNORECASE | re.UNICODE,
)
_HIGH_WORDS = re.compile(
    r"\b(bleeding|head.?injur|trapped|rape|assault|ਖੂਨ|खून)\b",
    re.IGNORECASE | re.UNICODE,
)


def _keyword_classify(text: str) -> Tuple[List[str], int]:
    categories = [cat for cat, pat in _PATTERNS.items() if pat.search(text)]
    if not categories:
        return [], IncidentSeverity.LOW

    if _CRITICAL_WORDS.search(text):
        severity = IncidentSeverity.CRITICAL
    elif _HIGH_WORDS.search(text):
        severity = IncidentSeverity.HIGH
    elif IncidentCategory.MEDICAL in categories or IncidentCategory.GBV in categories:
        severity = IncidentSeverity.MEDIUM
    else:
        severity = IncidentSeverity.LOW

    return categories, severity


class Sentinel(BaseAgent):
    role = AgentRole.SENTINEL

    def __init__(self, llm_timeout_s: float = 1.8):
        self._llm = GeminiAdapter()
        self._llm_timeout = llm_timeout_s

    async def process(self, incident: Incident):
        t0 = time.perf_counter()

        # Fast path: deterministic keywords
        categories, severity = _keyword_classify(incident.raw_input)

        if not categories or severity <= IncidentSeverity.LOW:
            # Slow path: LLM classification (budget: 1.8s)
            try:
                import asyncio
                result = await asyncio.wait_for(
                    self._llm.classify_incident(incident.raw_input, incident.language_code),
                    timeout=self._llm_timeout,
                )
                if result.success:
                    d = result.data
                    categories = d.get("categories", categories) or categories
                    severity = d.get("severity", severity)
                    incident.intent_summary = d.get("intent_summary")
                    if d.get("language_code"):
                        incident.language_code = d["language_code"]
            except Exception:
                pass  # keyword result stands

        if not categories:
            categories = [IncidentCategory.MEDICAL]     # safe default

        incident.categories = categories
        incident.severity = int(severity)
        incident.status = IncidentStatus.TRIAGED
        if not incident.intent_summary:
            incident.intent_summary = f"{', '.join(categories)} (severity {severity}/5)"

        elapsed_ms = (time.perf_counter() - t0) * 1000
        return incident, "triage_complete", {
            "categories": categories,
            "severity": severity,
            "intent_summary": incident.intent_summary,
            "elapsed_ms": round(elapsed_ms, 1),
            "method": "keyword+llm" if severity <= IncidentSeverity.LOW else "keyword",
        }
