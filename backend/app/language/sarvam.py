"""
Sarvam AI wrapper — STT, TTS, translation for 22 Indian languages.
API docs: https://docs.sarvam.ai
"""
import httpx
import base64
from app.config import get_settings

settings = get_settings()

BASE_URL = "https://api.sarvam.ai"

# Sarvam language codes (BCP-47 style)
LANG_TO_SARVAM = {
    "hi": "hi-IN", "bn": "bn-IN", "ta": "ta-IN", "te": "te-IN",
    "mr": "mr-IN", "gu": "gu-IN", "kn": "kn-IN", "ml": "ml-IN",
    "pa": "pa-IN", "or": "or-IN", "as": "as-IN", "ur": "ur-IN",
    "en": "en-IN",
}

SARVAM_TO_LANG = {v: k for k, v in LANG_TO_SARVAM.items()}


def _headers() -> dict:
    return {"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"}


async def sarvam_translate_to_english(text: str, source_lang: str) -> str:
    """Translate from an Indian language to English."""
    src = LANG_TO_SARVAM.get(source_lang, "hi-IN")
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{BASE_URL}/translate",
            headers=_headers(),
            json={
                "input": text,
                "source_language_code": src,
                "target_language_code": "en-IN",
                "speaker_gender": "Female",
                "mode": "formal",
                "model": "mayura:v1",
                "enable_preprocessing": True,
            },
        )
        resp.raise_for_status()
        return resp.json().get("translated_text", text)


async def sarvam_translate_from_english(text: str, target_lang: str) -> str:
    """Translate from English to an Indian language."""
    tgt = LANG_TO_SARVAM.get(target_lang, "hi-IN")
    if tgt == "en-IN":
        return text
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{BASE_URL}/translate",
            headers=_headers(),
            json={
                "input": text,
                "source_language_code": "en-IN",
                "target_language_code": tgt,
                "speaker_gender": "Female",
                "mode": "formal",
                "model": "mayura:v1",
                "enable_preprocessing": True,
            },
        )
        resp.raise_for_status()
        return resp.json().get("translated_text", text)


async def sarvam_stt(audio_bytes: bytes, language: str = "hi") -> str:
    """Speech-to-text via Sarvam saarika model."""
    lang_code = LANG_TO_SARVAM.get(language, "hi-IN")
    audio_b64 = base64.b64encode(audio_bytes).decode()
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{BASE_URL}/speech-to-text",
            headers=_headers(),
            json={
                "model": "saarika:v2",
                "language_code": lang_code,
                "audio": audio_b64,
                "with_timestamps": False,
            },
        )
        resp.raise_for_status()
        return resp.json().get("transcript", "")


async def sarvam_tts(text: str, language: str = "hi") -> bytes:
    """Text-to-speech via Sarvam bulbul model. Returns WAV bytes."""
    lang_code = LANG_TO_SARVAM.get(language, "hi-IN")
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{BASE_URL}/text-to-speech",
            headers=_headers(),
            json={
                "inputs": [text[:500]],  # Sarvam TTS char limit per call
                "target_language_code": lang_code,
                "speaker": "meera",
                "pitch": 0,
                "pace": 1.0,
                "loudness": 1.5,
                "speech_sample_rate": 22050,
                "enable_preprocessing": True,
                "model": "bulbul:v1",
            },
        )
        resp.raise_for_status()
        audio_b64 = resp.json()["audios"][0]
        return base64.b64decode(audio_b64)
