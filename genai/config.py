"""Configuration management for the WattWise Generative AI module (Google Gemini)."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "WattWise_Member5_ETL" / "data"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=str(MODULE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-flash-lite-latest", alias="GEMINI_MODEL")
    gemini_timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0, alias="GEMINI_TIMEOUT_SECONDS")
    gemini_max_retries: int = Field(default=2, ge=0, le=5, alias="GEMINI_MAX_RETRIES")
    gemini_temperature: float = Field(default=0.2, ge=0.0, le=1.0, alias="GEMINI_TEMPERATURE")

    ai_mock_mode: bool = Field(default=False, alias="AI_MOCK_MODE")
    data_dir: Path = Field(default=DEFAULT_DATA_DIR, alias="WATTWISE_DATA_DIR")

    default_currency: str = Field(default="INR", alias="DEFAULT_CURRENCY")
    max_chat_history_turns: int = Field(default=10, ge=1, le=30, alias="MAX_CHAT_HISTORY_TURNS")
    max_user_message_chars: int = Field(default=1500, ge=100, le=5000, alias="MAX_USER_MESSAGE_CHARS")

    @field_validator("gemini_api_key")
    @classmethod
    def normalize_blank_key(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped or stripped.startswith("your_") or stripped == "AIza...":
            return None
        return stripped

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def use_mock_mode(self) -> bool:
        return self.ai_mock_mode or not self.is_gemini_configured


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
