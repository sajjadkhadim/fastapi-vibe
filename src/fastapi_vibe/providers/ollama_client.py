import json
import logging
from collections.abc import Iterator

import httpx

from fastapi_vibe.core.config import Settings
from fastapi_vibe.core.logging import get_request_id
from fastapi_vibe.errors.llm import (
    LLMInvalidResponseError,
    LLMProviderUnavailableError,
    LLMTimeoutError,
    LLMUpstreamError,
)

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.model_name = settings.llm_model
        self._base_url = settings.llm_api_base_url.rstrip("/")
        self._timeout = settings.llm_timeout_seconds

    def _log_provider_failure(self, exc: Exception, *, operation: str, status_code: int | None = None) -> None:
        logger.warning(
            "LLM provider failure",
            extra={
                "request_id": get_request_id(),
                "provider": "ollama",
                "model": self.model_name,
                "operation": operation,
                "exception_type": type(exc).__name__,
                "status_code": status_code,
                "timeout_seconds": self._timeout,
            },
        )

    def is_ready(self) -> bool:
        try:
            response = httpx.get(f"{self._base_url}/api/version", timeout=self._timeout)
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            self._log_provider_failure(exc, operation="check_ready")
            return False

        if response.status_code >= 400:
            self._log_provider_failure(RuntimeError("provider_http_error"), operation="check_ready", status_code=response.status_code)
            return False

        try:
            payload = response.json()
        except ValueError as exc:
            self._log_provider_failure(exc, operation="check_ready")
            return False

        return isinstance(payload, dict) and bool(payload.get("version"))

    def generate(self, message: str) -> str:
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": message}],
            "stream": False,
        }

        try:
            response = httpx.post(
                f"{self._base_url}/api/chat",
                json=payload,
                timeout=self._timeout,
            )
        except httpx.TimeoutException as exc:
            self._log_provider_failure(exc, operation="generate")
            raise LLMTimeoutError("The AI provider timed out.") from exc
        except httpx.RequestError as exc:
            self._log_provider_failure(exc, operation="generate")
            raise LLMProviderUnavailableError("The AI provider is unavailable.") from exc

        if response.status_code >= 400:
            self._log_provider_failure(RuntimeError("provider_http_error"), operation="generate", status_code=response.status_code)
            raise LLMUpstreamError("The AI provider returned an unexpected error.")

        try:
            payload = response.json()
        except ValueError as exc:
            raise LLMInvalidResponseError("The AI provider returned an invalid response.") from exc

        message_data = payload.get("message")
        content = message_data.get("content") if isinstance(message_data, dict) else None

        if not isinstance(content, str) or not content.strip():
            raise LLMInvalidResponseError("The AI provider returned an invalid response.")

        return content

    def stream_generate(self, message: str) -> Iterator[str]:
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": message}],
            "stream": True,
        }

        try:
            with httpx.stream(
                "POST",
                f"{self._base_url}/api/chat",
                json=payload,
                timeout=self._timeout,
            ) as response:
                if response.status_code >= 400:
                    self._log_provider_failure(RuntimeError("provider_http_error"), operation="stream_generate", status_code=response.status_code)
                    raise LLMUpstreamError("The AI provider returned an unexpected error.")

                for line in response.iter_lines():
                    if not line:
                        continue

                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise LLMInvalidResponseError("The AI provider returned an invalid response.") from exc

                    if not isinstance(chunk, dict):
                        raise LLMInvalidResponseError("The AI provider returned an invalid response.")

                    message_data = chunk.get("message")
                    content = message_data.get("content") if isinstance(message_data, dict) else None
                    if isinstance(content, str) and content:
                        yield content
        except httpx.TimeoutException as exc:
            self._log_provider_failure(exc, operation="stream_generate")
            raise LLMTimeoutError("The AI provider timed out.") from exc
        except httpx.RequestError as exc:
            self._log_provider_failure(exc, operation="stream_generate")
            raise LLMProviderUnavailableError("The AI provider is unavailable.") from exc
