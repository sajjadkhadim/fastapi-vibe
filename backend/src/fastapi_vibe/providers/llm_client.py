from collections.abc import Iterator
from typing import Annotated, Protocol, runtime_checkable

from fastapi import Depends, HTTPException, status

from fastapi_vibe.core.config import Settings, get_settings
from fastapi_vibe.providers.ollama_client import OllamaClient


@runtime_checkable
class LLMClient(Protocol):
    model_name: str

    def generate(self, message: str) -> str:
        """Generate a response for the provided user message."""

    def stream_generate(self, message: str) -> Iterator[str]:
        """Generate a streaming response for the provided user message."""

    def is_ready(self) -> bool:
        """Return whether the provider can accept requests."""


class MockLLMClient:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def generate(self, message: str) -> str:
        return message

    def stream_generate(self, message: str) -> Iterator[str]:
        yield message

    def is_ready(self) -> bool:
        return True


def create_llm_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "ollama":
        return OllamaClient(settings)

    if settings.llm_provider == "mock":
        return MockLLMClient(settings.llm_model)

    raise ValueError("Unsupported LLM provider configuration.")


def get_llm_client(settings: Annotated[Settings, Depends(get_settings)]) -> LLMClient:

    print("=== LLM SETTINGS ===")
    print("provider:", settings.llm_provider)
    print("model:", settings.llm_model)
    print("base_url:", settings.llm_api_base_url)
    print("timeout:", settings.llm_timeout_seconds)
    print("max_retries:", settings.llm_max_retries)
    print("====================")
    try:
        return create_llm_client(settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Unsupported LLM provider configuration.",
        ) from exc
