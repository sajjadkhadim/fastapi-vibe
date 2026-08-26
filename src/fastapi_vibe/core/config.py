from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

APPLICATION_NAME = "fastapi-vibe"
APPLICATION_VERSION = "0.1.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")

    environment: str = "development"
    llm_provider: str = "ollama"
    llm_model: str = "gemma3:1b"
    llm_api_key: SecretStr | None = None
    llm_api_base_url: str = "http://localhost:11434"
    llm_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()
