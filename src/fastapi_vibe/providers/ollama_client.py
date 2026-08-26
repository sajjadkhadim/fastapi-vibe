from collections.abc import Iterator

import httpx
from fastapi import HTTPException, status

from fastapi_vibe.core.config import Settings


class OllamaClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.model_name = settings.llm_model
        self._base_url = settings.llm_api_base_url.rstrip("/")
        self._timeout = settings.llm_timeout_seconds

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
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="The AI provider timed out.",
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The AI provider is unavailable.",
            ) from exc

        if response.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The AI provider returned an error.",
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The AI provider returned an invalid response.",
            ) from exc

        message_data = payload.get("message")
        content = message_data.get("content") if isinstance(message_data, dict) else None

        if not isinstance(content, str) or not content.strip():
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The AI provider returned an invalid response.",
            )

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
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="The AI provider returned an error.",
                    )

                for line in response.iter_lines():
                    if not line:
                        continue

                    try:
                        chunk = httpx.Response(200, content=line).json()
                    except ValueError as exc:
                        raise HTTPException(
                            status_code=status.HTTP_502_BAD_GATEWAY,
                            detail="The AI provider returned an invalid response.",
                        ) from exc

                    message_data = chunk.get("message")
                    content = message_data.get("content") if isinstance(message_data, dict) else None
                    if isinstance(content, str) and content:
                        yield content
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="The AI provider timed out.",
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The AI provider is unavailable.",
            ) from exc
