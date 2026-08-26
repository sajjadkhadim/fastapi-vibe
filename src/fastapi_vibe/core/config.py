from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

APPLICATION_NAME = "fastapi-vibe"
APPLICATION_VERSION = "0.1.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")

    environment: str = "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
