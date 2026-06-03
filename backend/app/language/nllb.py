"""
NLLB-200 fallback for BIMSTEC languages not covered by Sarvam:
Burmese (my), Dzongkha (dz), Thai (th), Sinhala (si).
Uses HuggingFace inference API to avoid loading 3B model locally in hackathon.
"""
import httpx
from app.config import get_settings

settings = get_settings()

HF_INFERENCE_URL = "https://api-inference.huggingface.co/models/facebook/nllb-200-distilled-600M"

NLLB_LANG_CODES = {
    "my": "mya_Mymr",  # Burmese
    "dz": "dzo_Tibt",  # Dzongkha
    "th": "tha_Thai",  # Thai
    "si": "sin_Sinh",  # Sinhala
    "ne": "npi_Deva",  # Nepali
    "en": "eng_Latn",
}

BIMSTEC_LANGS = {"my", "dz", "th"}


async def nllb_translate(text: str, source_lang: str, target_lang: str = "en") -> str:
    src = NLLB_LANG_CODES.get(source_lang, "eng_Latn")
    tgt = NLLB_LANG_CODES.get(target_lang, "eng_Latn")

    headers = {"Authorization": f"Bearer {settings.hf_token}"}
    payload = {
        "inputs": text,
        "parameters": {"src_lang": src, "tgt_lang": tgt},
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(HF_INFERENCE_URL, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list) and data:
            return data[0].get("translation_text", text)
    return text


def needs_nllb(lang_code: str) -> bool:
    return lang_code in BIMSTEC_LANGS
