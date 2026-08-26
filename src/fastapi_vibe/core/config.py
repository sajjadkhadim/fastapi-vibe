from functools import lru_cache

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

APPLICATION_NAME = "fastapi-vibe"
APPLICATION_VERSION = "0.1.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    environment: str = "development"
    log_level: str = "INFO"
    llm_provider: str = "ollama"
    llm_model: str = "gemma3:1b"
    llm_api_key: SecretStr | None = None
    llm_api_base_url: str = "http://localhost:11434"
    llm_timeout_seconds: float = Field(default=30.0, gt=0)

    @field_validator("log_level", mode="before")
    @classmethod
    def validate_log_level(cls, value: str | None) -> str:
        if value is None:
            return "INFO"

        normalized = str(value).strip().upper()
        allowed_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalized not in allowed_levels:
            raise ValueError("log_level must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL.")
        return normalized

    @field_validator("llm_provider", mode="before")
    @classmethod
    def validate_provider(cls, value: str | None) -> str:
        if value is None:
            return "ollama"

        normalized = str(value).strip().lower()
        if normalized != "ollama":
            raise ValueError("Unsupported LLM provider. Only 'ollama' is currently supported.")
        return normalized

    @field_validator("llm_model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("llm_model must not be empty.")
        return trimmed

    @field_validator("llm_api_base_url", mode="before")
    @classmethod
    def validate_base_url(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("llm_api_base_url is required.")

        candidate = str(value).strip()
        if not candidate:
            raise ValueError("llm_api_base_url must not be empty.")

        parsed = AnyHttpUrl(candidate)
        return str(parsed).rstrip("/")

    @field_validator("llm_timeout_seconds", mode="before")
    @classmethod
    def validate_timeout(cls, value: object) -> float:
        try:
            timeout = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("llm_timeout_seconds must be a number greater than zero.") from exc

        if timeout <= 0:
            raise ValueError("llm_timeout_seconds must be greater than zero.")
        return timeout


@lru_cache
def get_settings() -> Settings:
    return Settings()
