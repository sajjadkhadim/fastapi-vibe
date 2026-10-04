from functools import lru_cache

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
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
    llm_max_retries: int = Field(default=2, ge=0)
    database_url: str = "sqlite+aiosqlite:///./fastapi_vibe.db"
    database_echo: bool = False
    auth_username: str = "admin"
    auth_password: SecretStr = SecretStr("change-me-in-development-use-a-real-secret")
    jwt_secret_key: SecretStr = SecretStr("change-me-in-development-use-a-real-secret")
    service_api_key: SecretStr = SecretStr("change-me-in-development-use-a-real-secret")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = Field(default=60, gt=0)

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

    @field_validator("llm_max_retries", mode="before")
    @classmethod
    def validate_max_retries(cls, value: object) -> int:
        try:
            retries = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("llm_max_retries must be an integer greater than or equal to zero.") from exc

        if retries < 0:
            raise ValueError("llm_max_retries must be greater than or equal to zero.")
        return retries

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        candidate = str(value).strip()
        if not candidate:
            raise ValueError("DATABASE_URL must not be empty.")
        return candidate

    @field_validator("auth_username")
    @classmethod
    def validate_auth_username(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("AUTH_USERNAME is required and must be a non-empty string.")

        candidate = str(value).strip()
        if not candidate:
            raise ValueError("AUTH_USERNAME is required and must be a non-empty string.")
        return candidate

    @field_validator("auth_password", mode="before")
    @classmethod
    def validate_auth_password(cls, value: object) -> SecretStr:
        if value is None:
            raise ValueError("AUTH_PASSWORD is required and must be a non-empty secret.")

        secret = str(value).strip()
        if not secret:
            raise ValueError("AUTH_PASSWORD is required and must be a non-empty secret.")
        return SecretStr(secret)

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        normalized = str(value).strip()
        if normalized != "HS256":
            raise ValueError("JWT algorithm must be HS256.")
        return normalized

    @field_validator("jwt_secret_key", mode="before")
    @classmethod
    def validate_jwt_secret_key(cls, value: object) -> SecretStr:
        if value is None:
            raise ValueError("JWT_SECRET_KEY is required and must be a non-empty secret.")

        secret = str(value).strip()
        if not secret:
            raise ValueError("JWT_SECRET_KEY is required and must be a non-empty secret.")
        return SecretStr(secret)

    @field_validator("service_api_key", mode="before")
    @classmethod
    def validate_service_api_key(cls, value: object) -> SecretStr:
        if value is None:
            raise ValueError("SERVICE_API_KEY is required and must be a non-empty secret.")

        secret = str(value).strip()
        if not secret:
            raise ValueError("SERVICE_API_KEY is required and must be a non-empty secret.")

        return SecretStr(secret)

    @model_validator(mode="after")
    def validate_production_security_settings(self) -> "Settings":
        environment = str(self.environment).strip().lower()
        secret = self.jwt_secret_key.get_secret_value().strip()
        auth_password = self.auth_password.get_secret_value().strip()
        service_api_key = self.service_api_key.get_secret_value().strip()
        placeholder_values = {
            "change-me-in-development",
            "change-me-in-development-use-a-real-secret",
            "development-secret",
            "replace-me",
            "secret",
        }

        if environment == "production" and secret.lower() in placeholder_values:
            raise ValueError(
                "JWT_SECRET_KEY must be set to a real secret in production. "
                "Do not use the development placeholder value."
            )

        if environment == "production" and auth_password.lower() in placeholder_values:
            raise ValueError(
                "AUTH_PASSWORD must be set to a real secret in production. "
                "Do not use the development placeholder value."
            )

        if environment == "production" and service_api_key.lower() in placeholder_values:
            raise ValueError(
                "SERVICE_API_KEY must be set to a real secret in production. "
                "Do not use the development placeholder value."
            )

        if self.jwt_algorithm != "HS256":
            raise ValueError("JWT algorithm must be HS256.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
