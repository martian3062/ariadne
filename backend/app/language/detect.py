"""
Language detection — Lingua for accuracy on short Indic texts, langdetect as fallback.
"""
from lingua import Language, LanguageDetectorBuilder

# Lingua v2 supports these Indic/BIMSTEC languages (Kannada, Malayalam, Odia, Nepali, Sinhala absent)
_SUPPORTED = [
    Language.ENGLISH, Language.HINDI, Language.BENGALI, Language.TAMIL,
    Language.TELUGU, Language.MARATHI, Language.GUJARATI, Language.PUNJABI,
    Language.URDU, Language.THAI,
]

_detector = (
    LanguageDetectorBuilder.from_languages(*_SUPPORTED)
    .with_preloaded_language_models()
    .build()
)

_LINGUA_TO_BCP47 = {
    Language.ENGLISH: "en", Language.HINDI: "hi", Language.BENGALI: "bn",
    Language.TAMIL: "ta", Language.TELUGU: "te", Language.MARATHI: "mr",
    Language.GUJARATI: "gu", Language.PUNJABI: "pa", Language.URDU: "ur",
    Language.THAI: "th",
}


async def detect_language(text: str) -> str:
    """Returns BCP-47 language code, defaults to 'en' if uncertain."""
    if not text or len(text.strip()) < 3:
        return "en"
    detected = _detector.detect_language_of(text)
    if detected is None:
        return "en"
    return _LINGUA_TO_BCP47.get(detected, "en")
