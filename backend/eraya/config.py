"""ERAYA configuration — inherits and extends main app config settings."""
from __future__ import annotations

from pathlib import Path
from app.config import get_settings

_ROOT = Path(__file__).parent.parent.parent  # backend/eraya/config.py → repo root
settings = get_settings()

# ── Service & Mode ────────────────────────────────────────────────────────────
MOCK_MODE: bool = settings.eraya_mock_mode
ERAYA_PORT: int = settings.eraya_port
ERAYA_SECRET_KEY: str = settings.eraya_secret_key

# ── LLM backbone (Groq primary, Gemini fallback) ──────────────────────────────
GROQ_API_KEY: str = settings.groq_api_key
GEMINI_API_KEY: str = settings.gemini_api_key
LLM_MODEL_GROQ: str = "llama-3.3-70b-versatile"
LLM_MODEL_GEMINI: str = "gemini-1.5-flash"

# ── Language / voice ──────────────────────────────────────────────────────────
SARVAM_API_KEY: str = settings.sarvam_api_key
BHASHINI_API_KEY: str = settings.bhashini_api_key
BHASHINI_USER_ID: str = settings.bhashini_user_id

# ── Communications ────────────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID: str = settings.twilio_account_sid
TWILIO_AUTH_TOKEN: str = settings.twilio_auth_token
TWILIO_PHONE: str = settings.twilio_phone_number
WHATSAPP_ACCESS_TOKEN: str = settings.whatsapp_access_token

# ── Mapping ───────────────────────────────────────────────────────────────────
GOOGLE_MAPS_KEY: str = settings.google_maps_api_key
OPENCELLID_KEY: str = settings.opencellid_api_key

# ── Storage ───────────────────────────────────────────────────────────────────
WEB3_STORAGE_TOKEN: str = settings.web3_storage_token
IPFS_GATEWAY: str = settings.ipfs_gateway

# ── Government APIs ───────────────────────────────────────────────────────────
DIGILOCKER_CLIENT_ID: str = settings.digilocker_client_id
DIGILOCKER_CLIENT_SECRET: str = settings.digilocker_client_secret
EDAAKHIL_API_KEY: str = settings.edaakhil_api_key

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL: str = settings.database_url
REDIS_URL: str = settings.redis_url

# ── Encryption ────────────────────────────────────────────────────────────────
ERAYA_PUBLIC_KEY_B64: str = settings.eraya_public_key_b64

# ── i18n ──────────────────────────────────────────────────────────────────────
I18N_DIR: Path = Path(__file__).parent / "i18n"
DEFAULT_LANGUAGE: str = "en"
SUPPORTED_LANGUAGES = [
    "en", "hi", "pa", "ta", "bn",         # core 5 (fully translated)
    "te", "mr", "gu", "ur", "kn",         # tier 2 (translated)
    "ml", "or", "as", "sat", "kok",       # tier 3 (stub)
    "mai", "mni", "doi", "sd", "sa",      # tier 4 (stub)
    "ne", "brx", "ks",                    # tier 5 (stub)
]
