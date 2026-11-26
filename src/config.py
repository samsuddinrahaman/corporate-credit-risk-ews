"""Central configuration loader for CreditWatch EWS."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    APP_NAME: str = "Corporate Credit Risk & Early Warning System"
    APP_SHORT_NAME: str = "CreditWatch EWS"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'creditwatch_ews.db').as_posix()}"

    JWT_SECRET_KEY: str = "dev-only-change-this-secret-key-for-local-demo"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DATA_PROFILE: str = "dev"
    RANDOM_SEED: int = 42

    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    API_BASE_URL: str = "http://127.0.0.1:8000"
    STREAMLIT_PORT: int = 8501

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


def load_yaml_config(filename: str) -> dict[str, Any]:
    """Load a YAML configuration file from the config/ directory."""
    path = BASE_DIR / "config" / filename
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)
