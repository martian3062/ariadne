"""
Bhashini adapter — Govt of India free tier.
ASR (speech → text), TTS (text → speech), NMT (translation).
Covers all 22 scheduled Indian languages.

Bhashini API reference: https://bhashini.gov.in/ulca/search/apis
Mock mode returns plausible transliterated strings.
"""
from __future__ import annotations

import base64
from typing import Optional

import httpx

from .base import BaseAdapter, AdapterResult
from eraya import config

_API = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"

# Bhashini pipeline task type IDs (from ULCA docs)
_ASR_TASK = "asr"
_TTS_TASK = "tts"
_NMT_TASK = "translation"

# Mock translations for the demo (Punjabi emergency scenario)
_MOCK_TRANSLATIONS = {
    ("en", "pa"): {
        "Ambulance has been dispatched. ETA 8 minutes.":
            "ਐਂਬੂਲੈਂਸ ਭੇਜ ਦਿੱਤੀ ਗਈ ਹੈ। 8 ਮਿੰਟ ਵਿੱਚ ਪਹੁੰਚੇਗੀ।",
        "Police have been notified.":
            "ਪੁਲਿਸ ਨੂੰ ਸੂਚਿਤ ਕਰ ਦਿੱਤਾ ਗਿਆ ਹੈ।",
        "Your case recovery code is:":
            "ਤੁਹਾਡਾ ਕੇਸ ਰਿਕਵਰੀ ਕੋਡ ਹੈ:",
        "FIR has been drafted in Punjabi and English.":
            "FIR ਪੰਜਾਬੀ ਅਤੇ ਅੰਗਰੇਜ਼ੀ ਵਿੱਚ ਤਿਆਰ ਕੀਤੀ ਗਈ ਹੈ।",
        "Stay calm. Help is on the way.":
            "ਸ਼ਾਂਤ ਰਹੋ। ਮਦਦ ਆ ਰਹੀ ਹੈ।",
    },
    ("pa", "en"): {
        "ਸੜਕ ਹਾਦਸਾ": "road accident",
        "ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ": "hit and run",
        "ਮੈਨੂੰ ਦਰਦ ਹੈ": "I am in pain",
    },
}


class BhashiniAdapter(BaseAdapter):

    async def translate(
        self, text: str, source_lang: str, target_lang: str
    ) -> AdapterResult:
        if self.mock:
            key = (source_lang, target_lang)
            translated = _MOCK_TRANSLATIONS.get(key, {}).get(text, f"[{target_lang}] {text}")
            return AdapterResult(
                success=True,
                data={"translated_text": translated, "source": source_lang, "target": target_lang},
                mock=True,
            )
        return await self._timed_async(self._live_translate(text, source_lang, target_lang))

    async def _live_translate(
        self, text: str, source_lang: str, target_lang: str
    ) -> AdapterResult:
        payload = {
            "pipelineTasks": [{
                "taskType": _NMT_TASK,
                "config": {"language": {"sourceLanguage": source_lang, "targetLanguage": target_lang}},
            }],
            "inputData": {"input": [{"source": text}]},
        }
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                _API,
                json=payload,
                headers={
                    "Authorization": config.BHASHINI_API_KEY,
                    "userID": config.BHASHINI_USER_ID,
                    "ulcaApiKey": config.BHASHINI_API_KEY,
                },
            )
            r.raise_for_status()
            out = r.json()
            translated = out["pipelineResponse"][0]["output"][0]["target"]
            return AdapterResult(success=True, data={"translated_text": translated})

    async def transcribe(
        self, audio_b64: str, language: str = "pa"
    ) -> AdapterResult:
        """Speech → text (ASR)."""
        if self.mock:
            return AdapterResult(
                success=True,
                data={"transcript": "ਸੜਕ ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ", "language": language},
                mock=True,
            )
        payload = {
            "pipelineTasks": [{
                "taskType": _ASR_TASK,
                "config": {"language": {"sourceLanguage": language}},
            }],
            "inputData": {"audio": [{"audioContent": audio_b64}]},
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                _API, json=payload,
                headers={"Authorization": config.BHASHINI_API_KEY, "userID": config.BHASHINI_USER_ID},
            )
            r.raise_for_status()
            out = r.json()
            text = out["pipelineResponse"][0]["output"][0]["source"]
            return AdapterResult(success=True, data={"transcript": text, "language": language})

    async def synthesize(
        self, text: str, language: str = "pa", gender: str = "female"
    ) -> AdapterResult:
        """Text → speech (TTS). Returns base64 audio."""
        if self.mock:
            return AdapterResult(
                success=True,
                data={"audio_b64": "MOCK_AUDIO_BASE64", "language": language, "gender": gender},
                mock=True,
            )
        payload = {
            "pipelineTasks": [{
                "taskType": _TTS_TASK,
                "config": {
                    "language": {"sourceLanguage": language},
                    "gender": gender,
                },
            }],
            "inputData": {"input": [{"source": text}]},
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(
                _API, json=payload,
                headers={"Authorization": config.BHASHINI_API_KEY, "userID": config.BHASHINI_USER_ID},
            )
            r.raise_for_status()
            out = r.json()
            audio = out["pipelineResponse"][0]["audio"][0]["audioContent"]
            return AdapterResult(success=True, data={"audio_b64": audio, "language": language})
