"""Application configuration loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"

RECOMMENDED_GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3-32b",
]


class Settings(BaseSettings):
    """Typed runtime configuration for IncidentMind AI."""

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE) if DEFAULT_ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Groq LLM settings
    groq_api_key: str = Field(default="", description="Groq API key")
    groq_model: str = Field(default="openai/gpt-oss-120b")
    groq_fallback_model: str = Field(default="qwen/qwen3-32b")
    groq_timeout_seconds: float = Field(default=60.0, gt=0)

    # Hindsight memory settings
    hindsight_base_url: str = Field(default="http://localhost:8888")
    hindsight_api_key: str = Field(default="")
    hindsight_bank_id: str = Field(default="incidentmind-incidents")
    hindsight_timeout_seconds: float = Field(default=60.0, gt=0)

    # Server settings
    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_groq_configured(self) -> bool:
        key = self.groq_api_key.strip()
        return bool(key and not key.startswith("gsk_your_"))

    @property
    def sample_data_path(self) -> Path:
        return PROJECT_ROOT / "sample_data" / "incidents.json"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
