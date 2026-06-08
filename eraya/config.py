"""ERAYA configuration — extends existing NYAYA-RAKSHAK settings."""
from __future__ import annotations

import os
from pathlib import Path

_ROOT = Path(__file__).parent.parent

# ── Mock mode (safe default — demo works with zero API keys) ─────────────────
MOCK_MODE: bool = os.getenv("ERAYA_MOCK_MODE", "true").lower() in ("1", "true", "yes")

# ── ERAYA service ─────────────────────────────────────────────────────────────
ERAYA_PORT: int = int(os.getenv("ERAYA_PORT", "8003"))
ERAYA_SECRET_KEY: str = os.getenv("ERAYA_SECRET_KEY", "eraya_dev_secret_change_me")

# ── LLM backbone (Groq primary, Gemini fallback) ──────────────────────────────
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
LLM_MODEL_GROQ: str = "llama-3.3-70b-versatile"
LLM_MODEL_GEMINI: str = "gemini-1.5-flash"

# ── Language / voice ──────────────────────────────────────────────────────────
SARVAM_API_KEY: str = os.getenv("SARVAM_API_KEY", "")
BHASHINI_API_KEY: str = os.getenv("BHASHINI_API_KEY", "")
BHASHINI_USER_ID: str = os.getenv("BHASHINI_USER_ID", "")

# ── Communications ────────────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID: str = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN: str = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE: str = os.getenv("TWILIO_PHONE_NUMBER", "")
WHATSAPP_ACCESS_TOKEN: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "")

# ── Mapping ───────────────────────────────────────────────────────────────────
GOOGLE_MAPS_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", "")
OPENCELLID_KEY: str = os.getenv("OPENCELLID_API_KEY", "")

# ── Storage ───────────────────────────────────────────────────────────────────
WEB3_STORAGE_TOKEN: str = os.getenv("WEB3_STORAGE_TOKEN", "")
IPFS_GATEWAY: str = os.getenv("IPFS_GATEWAY", "https://api.web3.storage")

# ── Government APIs ───────────────────────────────────────────────────────────
DIGILOCKER_CLIENT_ID: str = os.getenv("DIGILOCKER_CLIENT_ID", "")
DIGILOCKER_CLIENT_SECRET: str = os.getenv("DIGILOCKER_CLIENT_SECRET", "")
EDAAKHIL_API_KEY: str = os.getenv("EDAAKHIL_API_KEY", "")

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://nyaya:rakshak2026@localhost:5432/nyayarakshak",
)
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/1")

# ── Encryption ────────────────────────────────────────────────────────────────
# Base64-encoded X25519 public key for libsodium sealed boxes.
# Generate: python -c "from nacl.public import PrivateKey; import base64; k=PrivateKey.generate(); print(base64.b64encode(bytes(k.public_key)).decode())"
ERAYA_PUBLIC_KEY_B64: str = os.getenv("ERAYA_PUBLIC_KEY_B64", "")

# ── i18n ──────────────────────────────────────────────────────────────────────
I18N_DIR: Path = _ROOT / "eraya" / "i18n"
DEFAULT_LANGUAGE: str = "en"
SUPPORTED_LANGUAGES = ["en", "hi", "pa", "ta", "bn", "te", "mr", "gu", "ur", "kn"]
