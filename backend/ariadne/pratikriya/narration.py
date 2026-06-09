"""
PRATIKRIYA — Multilingual incident narration.

Reuses NYAYA-RAKSHAK Sarvam stack to auto-write BTP incident reports
in Kannada / Hindi / Tamil from a structured ChallanPacket.

Two outputs:
  1. Short SMS notification to the vehicle owner (via registered mobile)
  2. Full BTP incident report in the officer's preferred language
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import httpx

_SARVAM_TRANSLATE_URL = "https://api.sarvam.ai/translate"
_SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"

# Language codes for Sarvam API
_LANG_MAP = {
    "kn": "kn-IN",   # Kannada
    "hi": "hi-IN",   # Hindi
    "ta": "ta-IN",   # Tamil
    "te": "te-IN",   # Telugu
    "mr": "mr-IN",   # Marathi
    "en": "en-IN",   # English (default)
}


async def generate_sms_notification(
    challan: dict,
    target_lang: str = "en",
) -> str:
    """
    Short SMS (~160 chars) to vehicle owner in their state's language.
    challan: ChallanPacket.to_dict()
    """
    en_text = (
        f"Traffic violation: {challan['violation_type'].replace('_', ' ').title()} "
        f"detected on vehicle {challan['plate_number']} at {challan['timestamp_ist'][:16]}. "
        f"Fine: ₹{challan['fine_min']}–{challan['fine_max']} under {challan['section']}. "
        f"Ref: {challan['challan_id'][:8].upper()}"
    )
    if target_lang == "en":
        return en_text
    return await _sarvam_translate(en_text, target_lang)


async def generate_btp_report(
    challan: dict,
    officer_lang: str = "kn",
    qwen_analysis: Optional[str] = None,
) -> str:
    """
    Full bilingual BTP incident report (English + regional language).
    qwen_analysis: optional scene description from Qwen3-VL.
    """
    lines = [
        f"INCIDENT REPORT — {challan['challan_id']}",
        f"Date/Time (IST): {challan['timestamp_ist']}",
        f"Camera: {challan['camera_id']}",
        f"Vehicle Plate: {challan['plate_number']} (conf: {challan['plate_confidence']:.0%})",
        f"Violation: {challan['violation_type'].replace('_', ' ').title()}",
        f"Section: {challan['section']}",
        f"Fine Range: ₹{challan['fine_min']} – ₹{challan['fine_max']}",
    ]
    if challan.get("speed_kmh"):
        lines.append(
            f"Recorded Speed: {challan['speed_kmh']:.1f} km/h "
            f"(Limit: {challan.get('speed_limit_kmh', '?')} km/h)"
        )
    if qwen_analysis:
        lines.append(f"Scene Analysis: {qwen_analysis}")
    lines.append(f"Evidence: {challan.get('evidence_frame_path', 'N/A')}")

    en_report = "\n".join(lines)

    if officer_lang == "en":
        return en_report

    regional = await _sarvam_translate(en_report, officer_lang)
    return f"{regional}\n\n---\n{en_report}"


async def _sarvam_translate(text: str, target_lang: str) -> str:
    api_key = os.getenv("SARVAM_API_KEY", "")
    if not api_key:
        return text  # fallback: return English

    sarvam_lang = _LANG_MAP.get(target_lang, "en-IN")
    payload = {
        "input": text,
        "source_language_code": "en-IN",
        "target_language_code": sarvam_lang,
        "speaker_gender": "Male",
        "mode": "formal",
        "model": "mayura:v1",
        "enable_preprocessing": True,
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            _SARVAM_TRANSLATE_URL,
            json=payload,
            headers={"api-subscription-key": api_key},
        )
        if resp.status_code == 200:
            data = resp.json()
            return data.get("translated_text", text)
    return text
