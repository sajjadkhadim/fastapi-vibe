import json

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from fastapi_vibe.app import create_app
from fastapi_vibe.core.config import Settings
from fastapi_vibe.providers.llm_client import get_llm_client
from fastapi_vibe.providers.ollama_client import OllamaClient


class FakeLLMClient:
    model_name = "fake-model"

    def generate(self, message: str) -> str:
        return f"echo: {message}"

    def stream_generate(self, message: str):
        yield f"chunk:{message}"


class FakeStreamingLLMClient:
    model_name = "stream-model"

    def generate(self, message: str) -> str:
        return message

    def stream_generate(self, message: str):
        yield f"first:{message}"
        yield f"second:{message}"


def test_ai_chat_returns_mocked_response() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello there"})

    assert response.status_code == 200
    assert response.json() == {"message": "echo: hello there", "model": "fake-model"}

    app.dependency_overrides.clear()


def test_ai_chat_validates_required_message() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={})

    assert response.status_code == 422
    payload = response.json()
    assert payload["error_code"] == "validation_error"
    assert payload["message"] == "Request validation failed"
    assert payload["details"]

    app.dependency_overrides.clear()


def test_ai_chat_stream_returns_ndjson_chunks() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeStreamingLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat/stream", json={"message": "hello"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    payload = [json.loads(line) for line in response.text.strip().splitlines()]
    assert payload == [
        {"message": "first:hello", "model": "stream-model"},
        {"message": "second:hello", "model": "stream-model"},
    ]

    app.dependency_overrides.clear()


def test_ai_chat_uses_default_not_configured_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app()

    def fake_generate(self: OllamaClient, message: str) -> str:
        del message
        raise HTTPException(status_code=503, detail="The AI provider is unavailable.")

    monkeypatch.setattr("fastapi_vibe.providers.ollama_client.OllamaClient.generate", fake_generate)

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"})

    assert response.status_code == 503
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "The AI provider is unavailable."


def test_ollama_client_returns_only_generated_text(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
        assert url == "http://localhost:11434/api/chat"
        assert json == {
            "model": "gemma3:1b",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": False,
        }
        assert timeout == 30.0
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "hello from ollama"}})

    monkeypatch.setattr(httpx, "post", fake_post)

    client = OllamaClient(settings)
    assert client.generate("hello") == "hello from ollama"


def test_ollama_client_streams_ndjson_content(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    class FakeStreamResponse:
        status_code = 200

        def __init__(self, lines: list[str]) -> None:
            self._lines = lines

        def __enter__(self) -> "FakeStreamResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def iter_lines(self):
            return iter(self._lines)

    def fake_stream(method: str, url: str, json: dict[str, object], timeout: float):
        assert method == "POST"
        assert url == "http://localhost:11434/api/chat"
        assert json == {
            "model": "gemma3:1b",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        }
        assert timeout == 30.0
        return FakeStreamResponse([
            '{"message":{"role":"assistant","content":"hello"}}',
            '{"message":{"role":"assistant","content":" there"}}',
        ])

    monkeypatch.setattr(httpx, "stream", fake_stream)

    client = OllamaClient(settings)
    assert list(client.stream_generate("hello")) == ["hello", " there"]


def test_ollama_client_raises_for_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
        del url, json, timeout
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx, "post", fake_post)

    client = OllamaClient(settings)
    with pytest.raises(HTTPException) as exc_info:
        client.generate("hello")

    assert exc_info.value.status_code == 504
    assert exc_info.value.detail == "The AI provider timed out."
