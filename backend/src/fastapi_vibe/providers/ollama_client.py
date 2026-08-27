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
        self._max_retries = int(settings.llm_max_retries)

    def _log_provider_failure(
        self,
        exc: Exception,
        *,
        operation: str,
        status_code: int | None = None,
        failure_category: str | None = None,
        level: str = "warning",
    ) -> None:
        logger.log(
            getattr(logging, level.upper(), logging.WARNING),
            "LLM provider failure",
            extra={
                "request_id": get_request_id(),
                "provider": "ollama",
                "model": self.model_name,
                "operation": operation,
                "exception_type": type(exc).__name__,
                "status_code": status_code,
                "failure_category": failure_category,
                "timeout_seconds": self._timeout,
            },
        )

    def _log_retry(
        self,
        *,
        operation: str,
        attempt: int,
        failure_category: str,
        status_code: int | None = None,
    ) -> None:
        logger.warning(
            "LLM provider retrying request",
            extra={
                "request_id": get_request_id(),
                "provider": "ollama",
                "model": self.model_name,
                "operation": operation,
                "attempt": attempt + 1,
                "max_retries": self._max_retries,
                "failure_category": failure_category,
                "status_code": status_code,
            },
        )

    def _is_retryable_status(self, status_code: int) -> bool:
        return status_code in {502, 503, 504}

    def _raise_http_error(self, *, operation: str, status_code: int, exc: Exception | None = None) -> None:
        if status_code == 502:
            self._log_provider_failure(
                exc or RuntimeError("provider_http_error"),
                operation=operation,
                status_code=status_code,
                failure_category="upstream_error",
                level="error",
            )
            raise LLMUpstreamError("The AI provider returned an unexpected error.")

        if status_code == 503:
            self._log_provider_failure(
                exc or RuntimeError("provider_http_error"),
                operation=operation,
                status_code=status_code,
                failure_category="provider_unavailable",
                level="error",
            )
            raise LLMProviderUnavailableError("LLM provider unavailable")

        if status_code == 504:
            self._log_provider_failure(
                exc or RuntimeError("provider_http_error"),
                operation=operation,
                status_code=status_code,
                failure_category="timeout",
                level="error",
            )
            raise LLMTimeoutError("LLM provider timed out")

        self._log_provider_failure(
            exc or RuntimeError("provider_http_error"),
            operation=operation,
            status_code=status_code,
            failure_category="upstream_error",
            level="error",
        )
        raise LLMUpstreamError("The AI provider returned an unexpected error.")

    def _raise_transport_error(self, *, operation: str, exc: Exception) -> None:
        if isinstance(exc, httpx.TimeoutException):
            self._log_provider_failure(exc, operation=operation, failure_category="timeout", level="error")
            raise LLMTimeoutError("LLM provider timed out") from exc

        self._log_provider_failure(exc, operation=operation, failure_category="connection_error", level="error")
        raise LLMProviderUnavailableError("LLM provider unavailable") from exc

    def is_ready(self) -> bool:
        try:
            response = httpx.get(f"{self._base_url}/api/version", timeout=self._timeout)
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            self._log_provider_failure(exc, operation="check_ready", failure_category="connection_error")
            return False

        if response.status_code >= 400:
            self._log_provider_failure(
                RuntimeError("provider_http_error"),
                operation="check_ready",
                status_code=response.status_code,
                failure_category="provider_unavailable",
            )
            return False

        try:
            payload = response.json()
        except ValueError as exc:
            self._log_provider_failure(exc, operation="check_ready", failure_category="invalid_response")
            return False

        return isinstance(payload, dict) and bool(payload.get("version"))

    def generate(self, message: str) -> str:
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": message}],
            "stream": False,
        }

        for attempt in range(self._max_retries + 1):
            try:
                response = httpx.post(
                    f"{self._base_url}/api/chat",
                    json=payload,
                    timeout=self._timeout,
                )
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < self._max_retries:
                    self._log_retry(
                        operation="generate",
                        attempt=attempt,
                        failure_category="timeout" if isinstance(exc, httpx.TimeoutException) else "connection_error",
                    )
                    continue
                self._raise_transport_error(operation="generate", exc=exc)

            if response.status_code in {502, 503, 504}:
                if attempt < self._max_retries:
                    self._log_retry(
                        operation="generate",
                        attempt=attempt,
                        failure_category={502: "upstream_error", 503: "provider_unavailable", 504: "timeout"}[response.status_code],
                        status_code=response.status_code,
                    )
                    continue
                self._raise_http_error(operation="generate", status_code=response.status_code)

            if response.status_code >= 400:
                self._raise_http_error(operation="generate", status_code=response.status_code, exc=RuntimeError("provider_http_error"))

            try:
                payload_response = response.json()
            except ValueError as exc:
                raise LLMInvalidResponseError("The AI provider returned an invalid response.") from exc

            message_data = payload_response.get("message")
            content = message_data.get("content") if isinstance(message_data, dict) else None

            if not isinstance(content, str) or not content.strip():
                raise LLMInvalidResponseError("The AI provider returned an invalid response.")

            return content

        raise LLMProviderUnavailableError("LLM provider unavailable")

    def stream_generate(self, message: str) -> Iterator[str]:
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": message}],
            "stream": True,
        }

        for attempt in range(self._max_retries + 1):
            try:
                with httpx.stream(
                    "POST",
                    f"{self._base_url}/api/chat",
                    json=payload,
                    timeout=self._timeout,
                ) as response:
                    if response.status_code in {502, 503, 504}:
                        if attempt < self._max_retries:
                            self._log_retry(
                                operation="stream_generate",
                                attempt=attempt,
                                failure_category={502: "upstream_error", 503: "provider_unavailable", 504: "timeout"}[response.status_code],
                                status_code=response.status_code,
                            )
                            continue
                        self._raise_http_error(operation="stream_generate", status_code=response.status_code)

                    if response.status_code >= 400:
                        self._raise_http_error(
                            operation="stream_generate",
                            status_code=response.status_code,
                            exc=RuntimeError("provider_http_error"),
                        )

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
                    return
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < self._max_retries:
                    self._log_retry(
                        operation="stream_generate",
                        attempt=attempt,
                        failure_category="timeout" if isinstance(exc, httpx.TimeoutException) else "connection_error",
                    )
                    continue
                self._raise_transport_error(operation="stream_generate", exc=exc)

        raise LLMProviderUnavailableError("LLM provider unavailable")
