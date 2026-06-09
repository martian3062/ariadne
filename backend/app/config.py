from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Always resolve .env from the repo root regardless of CWD
_REPO_ROOT = Path(__file__).parent.parent.parent  # backend/app/config.py → repo root
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    # App
    app_env: str = "development"
    secret_key: str = "change_me_in_production"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    # LLMs
    groq_api_key: str = ""
    hf_token: str = ""
    zerve_api_key: str = ""
    tinyfish_api_key: str = ""

    # Language
    sarvam_api_key: str = ""
    bhashini_api_key: str = ""

    # Vector / DB
    pinecone_api_key: str = ""
    pinecone_index_name: str = "ariadne"
    pinecone_environment: str = "us-east-1"
    cyborg_api_key: str = ""

    # Tools
    firecrawl_api_key: str = ""

    # Channels
    whatsapp_verify_token: str = "ariadne_verify_2026"
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    # PostgreSQL
    database_url: str = "postgresql+asyncpg://ariadne:ariadne2026@localhost:5432/ariadne"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "ariadne2026"

    # Cache
    hf_home: str = "E:/cache/huggingface"
    model_cache_dir: str = "E:/cache/models"
    osrm_data_dir: str = "E:/cache/osrm"

    # Bhashini / Language
    bhashini_user_id: str = ""

    # Eraya Agent Swarm Settings
    eraya_mock_mode: bool = True
    eraya_port: int = 8003
    eraya_secret_key: str = "eraya_dev_secret_change_me"
    gemini_api_key: str = ""
    google_maps_api_key: str = ""
    opencellid_api_key: str = ""
    web3_storage_token: str = ""
    ipfs_gateway: str = "https://api.web3.storage"
    digilocker_client_id: str = ""
    digilocker_client_secret: str = ""
    edaakhil_api_key: str = ""
    eraya_public_key_b64: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
