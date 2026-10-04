import asyncio
from http import client
import json

import httpx
import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from fastapi_vibe.app import create_app
from fastapi_vibe.core.config import Settings, get_settings
from fastapi_vibe.core.security import create_access_token, decode_access_token
from fastapi_vibe.errors.llm import (
    LLMProviderUnavailableError,
    LLMTimeoutError,
    LLMUpstreamError,
)
from fastapi_vibe.providers.llm_client import create_llm_client, get_llm_client
from fastapi_vibe.providers.ollama_client import OllamaClient
from fastapi_vibe.services.background import record_ai_audit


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


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token('test-user')}"}


def test_ai_chat_rejects_malformed_jwt() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post(
        "/api/v1/ai/chat",
        json={"message": "hello"},
        headers={"Authorization": "Bearer not-a-valid-jwt-token"},
    )

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Invalid authentication credentials"
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "not-a-valid-jwt-token" not in response.text
    assert "secret" not in response.text.lower()

    app.dependency_overrides.clear()


def test_ai_chat_rejects_expired_jwt() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    token = jwt.encode(
        {"sub": "test-user", "exp": 1},
        get_settings().jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Token has expired"
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "Token has expired" in response.text

    app.dependency_overrides.clear()


def test_ai_chat_rejects_jwt_signed_with_wrong_secret() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    token = jwt.encode(
        {"sub": "test-user", "exp": 9999999999},
        "wrong-secret-value-that-does-not-match",
        algorithm="HS256",
    )

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Invalid authentication credentials"
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "wrong-secret-value-that-does-not-match" not in response.text
    assert "signature" not in response.text.lower()

    app.dependency_overrides.clear()


def test_settings_default_values(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    for key in [
        "ENVIRONMENT",
        "LLM_PROVIDER",
        "LLM_MODEL",
        "LLM_API_KEY",
        "LLM_API_BASE_URL",
        "LLM_TIMEOUT_SECONDS",
        "LLM_MAX_RETRIES",
    ]:
        monkeypatch.delenv(key, raising=False)

    get_settings.cache_clear()
    settings = Settings()

    assert settings.environment == "development"
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "gemma3:1b"
    assert settings.llm_api_base_url == "http://localhost:11434"
    assert settings.llm_timeout_seconds == 30.0
    assert settings.llm_max_retries == 2
    assert settings.llm_api_key is None


def test_settings_loads_environment_overrides(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv("LLM_API_BASE_URL", "https://example.com")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "12.5")
    monkeypatch.setenv("LLM_MAX_RETRIES", "4")
    monkeypatch.setenv("LLM_API_KEY", "super-secret-key")

    get_settings.cache_clear()
    settings = Settings()

    assert settings.environment == "production"
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "custom-model"
    assert settings.llm_api_base_url == "https://example.com"
    assert settings.llm_timeout_seconds == 12.5
    assert settings.llm_max_retries == 4
    assert settings.llm_api_key is not None
    assert settings.llm_api_key.get_secret_value() == "super-secret-key"


def test_settings_loads_from_dotenv_file(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "ENVIRONMENT=staging\n"
        "LLM_PROVIDER=ollama\n"
        "LLM_MODEL=dotenv-model\n"
        "LLM_API_BASE_URL=https://dotenv.example.com\n"
        "LLM_TIMEOUT_SECONDS=15\n"
        "LLM_MAX_RETRIES=3\n",
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    for key in [
        "ENVIRONMENT",
        "LLM_PROVIDER",
        "LLM_MODEL",
        "LLM_API_KEY",
        "LLM_API_BASE_URL",
        "LLM_TIMEOUT_SECONDS",
        "LLM_MAX_RETRIES",
    ]:
        monkeypatch.delenv(key, raising=False)

    settings = Settings()

    assert settings.environment == "staging"
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "dotenv-model"
    assert settings.llm_api_base_url == "https://dotenv.example.com"
    assert settings.llm_timeout_seconds == 15.0
    assert settings.llm_max_retries == 3


def test_settings_valid_log_levels() -> None:
    assert Settings(log_level="debug").log_level == "DEBUG"
    assert Settings(log_level="INFO").log_level == "INFO"
    assert Settings(log_level="warning").log_level == "WARNING"
    assert Settings(log_level="ERROR").log_level == "ERROR"


def test_settings_invalid_log_level() -> None:
    with pytest.raises(ValueError, match="log_level"):
        Settings(log_level="VERBOSE")


def test_settings_invalid_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    with pytest.raises(ValueError, match="greater than zero"):
        Settings(llm_timeout_seconds=0)


def test_settings_invalid_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        Settings(llm_provider="openai")


def test_settings_invalid_model() -> None:
    with pytest.raises(ValueError, match="llm_model"):
        Settings(llm_model="   ")


def test_settings_invalid_base_url() -> None:
    with pytest.raises(ValueError):
        Settings(llm_api_base_url="ftp://localhost")


def test_settings_secret_str_behaviour(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    settings = Settings(llm_api_key="strong-secret")
    assert settings.llm_api_key is not None
    assert settings.llm_api_key.get_secret_value() == "strong-secret"


def test_settings_require_real_secret_in_production() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(
            environment="production",
            jwt_secret_key="change-me-in-development",
            jwt_algorithm="HS256",
            jwt_access_token_expire_minutes=60,
        )


def test_create_access_token_round_trips() -> None:
    settings = Settings(
        jwt_secret_key="test-secret-key-long-enough-for-hs256-1234567890",
        jwt_algorithm="HS256",
        jwt_access_token_expire_minutes=60,
    )

    token = create_access_token("user-123")
    claims = decode_access_token(token)

    assert claims["sub"] == "user-123"
    assert settings.jwt_algorithm == "HS256"


def test_get_settings_cache_behaviour(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODEL", "cached-one")
    get_settings.cache_clear()
    first = get_settings()
    assert first.llm_model == "cached-one"

    monkeypatch.setenv("LLM_MODEL", "cached-two")
    get_settings.cache_clear()
    second = get_settings()
    assert second.llm_model == "cached-two"

    get_settings.cache_clear()


def test_create_llm_client_uses_ollama_provider() -> None:
    settings = Settings(llm_provider="ollama", llm_model="gemma3:1b")
    client = create_llm_client(settings)

    assert isinstance(client, OllamaClient)
    assert client.model_name == "gemma3:1b"


def test_create_llm_client_rejects_unsupported_provider() -> None:
    settings = Settings.model_construct(
        llm_provider="openai",
        llm_model="some-model",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        create_llm_client(settings)


def test_ai_chat_returns_mocked_response() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello there"}, headers=auth_headers())

    assert response.status_code == 200
    assert response.json() == {"message": "echo: hello there", "model": "fake-model"}

    app.dependency_overrides.clear()


def test_ai_chat_validates_required_message() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={}, headers=auth_headers())

    assert response.status_code == 422
    payload = response.json()
    assert payload["error_code"] == "validation_error"
    assert payload["message"] == "Request validation failed"
    assert payload["details"]

    app.dependency_overrides.clear()


def test_ai_chat_requires_authentication() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"})

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Authentication required"
    assert response.headers["WWW-Authenticate"] == "Bearer"

    app.dependency_overrides.clear()


def test_ai_chat_stream_requires_authentication() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeStreamingLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat/stream", json={"message": "hello"})

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Authentication required"
    assert response.headers["WWW-Authenticate"] == "Bearer"

    app.dependency_overrides.clear()


def test_ai_chat_stream_returns_ndjson_chunks() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeStreamingLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat/stream", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    payload = [json.loads(line) for line in response.text.strip().splitlines()]
    assert payload == [
        {"message": "first:hello", "model": "stream-model"},
        {"message": "second:hello", "model": "stream-model"},
    ]

    app.dependency_overrides.clear()


def test_chat_background_audit_uses_request_id_and_safe_metadata(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level("INFO", logger="fastapi_vibe.access"):
        asyncio.run(
            record_ai_audit(
                request_id="trace-abc",
                operation="chat",
                status="success",
                duration_ms=12.345,
            )
        )

    assert any(record.name == "fastapi_vibe.access" for record in caplog.records)
    audit_record = next(record for record in caplog.records if getattr(record, "request_id", None) == "trace-abc")
    assert audit_record.operation == "chat"
    assert audit_record.status == "success"
    assert audit_record.duration_ms == 12.35
    assert "hello" not in caplog.text
    assert "Authorization" not in caplog.text
    assert "secret" not in caplog.text.lower()


def test_ai_chat_schedules_background_audit(caplog: pytest.LogCaptureFixture) -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    calls: list[dict[str, object]] = []

    async def fake_record_ai_audit(*, request_id: str, operation: str, status: str, duration_ms: float) -> None:
        calls.append({
            "request_id": request_id,
            "operation": operation,
            "status": status,
            "duration_ms": duration_ms,
        })

    import fastapi_vibe.api.v1.ai as ai_module

    original = ai_module.background_service.record_ai_audit
    ai_module.background_service.record_ai_audit = fake_record_ai_audit
    try:
        with caplog.at_level("INFO", logger="fastapi_vibe.access"):
            client = TestClient(app)
            response = client.post("/api/v1/ai/chat", json={"message": "hello there"}, headers=auth_headers())

        assert response.status_code == 200
        assert response.headers["X-Request-ID"]
        assert len(calls) == 1
        assert calls[0]["request_id"] == response.headers["X-Request-ID"]
        assert calls[0]["operation"] == "chat"
        assert calls[0]["status"] == "success"
        assert isinstance(calls[0]["duration_ms"], float)
    finally:
        ai_module.background_service.record_ai_audit = original
        app.dependency_overrides.clear()


def test_ai_chat_stream_records_successful_audit(caplog: pytest.LogCaptureFixture) -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: FakeStreamingLLMClient()

    calls: list[dict[str, object]] = []

    async def fake_record_ai_audit(*, request_id: str, operation: str, status: str, duration_ms: float) -> None:
        calls.append({
            "request_id": request_id,
            "operation": operation,
            "status": status,
            "duration_ms": duration_ms,
        })

    import fastapi_vibe.api.v1.ai as ai_module

    original = ai_module.background_service.record_ai_audit
    ai_module.background_service.record_ai_audit = fake_record_ai_audit
    try:
        with caplog.at_level("INFO", logger="fastapi_vibe.access"):
            client = TestClient(app)
            response = client.post(
                "/api/v1/ai/chat/stream",
                json={"message": "hello"},
                headers=auth_headers(),
            )

        assert response.status_code == 200
        assert response.text
        assert len(calls) == 1
        assert calls[0]["request_id"] == response.headers["X-Request-ID"]
        assert calls[0]["operation"] == "chat_stream"
        assert calls[0]["status"] == "success"
        assert isinstance(calls[0]["duration_ms"], float)
    finally:
        ai_module.background_service.record_ai_audit = original
        app.dependency_overrides.clear()


def test_ai_chat_stream_failure_does_not_record_success_audit() -> None:
    app = create_app()

    class BrokenStreamingLLMClient:
        model_name = "broken-stream-model"

        def generate(self, message: str) -> str:
            del message
            return "ignored"

        def stream_generate(self, message: str):
            yield "first"
            raise LLMProviderUnavailableError("The AI provider is unavailable.")

    app.dependency_overrides[get_llm_client] = lambda: BrokenStreamingLLMClient()

    calls: list[dict[str, object]] = []

    async def fake_record_ai_audit(*, request_id: str, operation: str, status: str, duration_ms: float) -> None:
        calls.append({
            "request_id": request_id,
            "operation": operation,
            "status": status,
            "duration_ms": duration_ms,
        })

    import fastapi_vibe.api.v1.ai as ai_module

    original = ai_module.background_service.record_ai_audit
    ai_module.background_service.record_ai_audit = fake_record_ai_audit
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/ai/chat/stream",
            json={"message": "hello"},
            headers=auth_headers(),
        )

        assert response.status_code == 200
        assert calls == []
        assert 'The AI provider is unavailable.' in response.text
    finally:
        ai_module.background_service.record_ai_audit = original
        app.dependency_overrides.clear()


def test_ollama_client_retries_connection_failure_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
        llm_max_retries=2,
    )

    calls: list[str] = []

    def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
        del url, timeout
        calls.append(json["messages"][0]["content"])
        if len(calls) == 1:
            raise httpx.ConnectError("connection failed")
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "recovered"}})

    monkeypatch.setattr(httpx, "post", fake_post)

    client = OllamaClient(settings)
    assert client.generate("hello") == "recovered"
    assert len(calls) == 2


@pytest.mark.parametrize("status_code", [503, 502, 504])
def test_ollama_client_retries_retryable_http_statuses(
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
        llm_max_retries=2,
    )

    attempts = 0

    def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
        nonlocal attempts
        del url, json, timeout
        attempts += 1
        if attempts == 1:
            return httpx.Response(status_code, json={"error": "temporary outage"})
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "ok"}})

    monkeypatch.setattr(httpx, "post", fake_post)

    client = OllamaClient(settings)
    assert client.generate("hello") == "ok"
    assert attempts == 2


def test_ollama_client_does_not_retry_permanent_http_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
        llm_max_retries=2,
    )

    for status_code in (400, 401, 403, 404, 422):
        calls = 0

        def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
            nonlocal calls
            del url, json, timeout
            calls += 1
            return httpx.Response(status_code, json={"error": "bad request"})

        monkeypatch.setattr(httpx, "post", fake_post)
        client = OllamaClient(settings)

        with pytest.raises(LLMUpstreamError):
            client.generate("hello")

        assert calls == 1


def test_ollama_client_max_retries_is_explicit_and_deterministic(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
        llm_max_retries=2,
    )

    attempts = 0

    def fake_post(url: str, json: dict[str, object], timeout: float) -> httpx.Response:
        nonlocal attempts
        del url, json, timeout
        attempts += 1
        return httpx.Response(503, json={"error": "temporary outage"})

    monkeypatch.setattr(httpx, "post", fake_post)

    client = OllamaClient(settings)
    with pytest.raises(LLMProviderUnavailableError):
        client.generate("hello")

    assert attempts == 3


def test_ai_chat_uses_default_not_configured_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app()

    def fake_generate(self: OllamaClient, message: str) -> str:
        del message
        raise HTTPException(status_code=503, detail="The AI provider is unavailable.")

    monkeypatch.setattr("fastapi_vibe.providers.ollama_client.OllamaClient.generate", fake_generate)

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 503
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "The AI provider is unavailable."


def test_ollama_client_ready_when_version_endpoint_responds(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    def fake_get(url: str, timeout: float) -> httpx.Response:
        assert url == "http://localhost:11434/api/version"
        assert timeout == 30.0
        return httpx.Response(200, json={"version": "0.9.0"})

    monkeypatch.setattr(httpx, "get", fake_get)

    client = OllamaClient(settings)
    assert client.is_ready() is True


def test_ollama_client_ready_false_on_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    def fake_get(url: str, timeout: float) -> httpx.Response:
        del url, timeout
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx, "get", fake_get)

    client = OllamaClient(settings)
    assert client.is_ready() is False


def test_ollama_client_ready_false_on_connection_error(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider="ollama",
        llm_model="gemma3:1b",
        llm_api_base_url="http://localhost:11434",
        llm_timeout_seconds=30.0,
    )

    def fake_get(url: str, timeout: float) -> httpx.Response:
        del url, timeout
        raise httpx.RequestError("connection failed")

    monkeypatch.setattr(httpx, "get", fake_get)

    client = OllamaClient(settings)
    assert client.is_ready() is False


def test_ready_endpoint_returns_200_when_ollama_is_healthy(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app()

    class ReadyLLMClient:
        model_name = "gemma3:1b"

        def generate(self, message: str) -> str:
            return message

        def stream_generate(self, message: str):
            yield message

        def is_ready(self) -> bool:
            return True

    app.dependency_overrides[get_llm_client] = lambda: ReadyLLMClient()
    client = TestClient(app)
    response = client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "provider": "ollama", "model": "gemma3:1b"}

    app.dependency_overrides.clear()


def test_ready_endpoint_returns_503_when_ollama_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app()

    class UnreadyLLMClient:
        model_name = "gemma3:1b"

        def generate(self, message: str) -> str:
            return message

        def stream_generate(self, message: str):
            yield message

        def is_ready(self) -> bool:
            return False

    app.dependency_overrides[get_llm_client] = lambda: UnreadyLLMClient()
    client = TestClient(app)
    response = client.get("/api/v1/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "provider": "ollama",
        "model": "gemma3:1b",
        "details": "Ollama is unavailable",
    }

    app.dependency_overrides.clear()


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
    with pytest.raises(Exception) as exc_info:
        client.generate("hello")

    assert exc_info.value.__class__.__name__ == "LLMTimeoutError"
    assert str(exc_info.value) == "LLM provider timed out"


class TimeoutLLMClient:
    model_name = "timeout-model"

    def generate(self, message: str) -> str:
        del message
        raise LLMTimeoutError("LLM provider timed out")

    def stream_generate(self, message: str):
        del message
        raise LLMTimeoutError("LLM provider timed out")


class UnavailableLLMClient:
    model_name = "unavailable-model"

    def generate(self, message: str) -> str:
        del message
        raise LLMProviderUnavailableError("LLM provider unavailable")

    def stream_generate(self, message: str):
        del message
        raise LLMProviderUnavailableError("LLM provider unavailable")


class UpstreamLLMClient:
    model_name = "upstream-model"

    def generate(self, message: str) -> str:
        del message
        raise LLMUpstreamError("The AI provider returned an unexpected error.")

    def stream_generate(self, message: str):
        del message
        raise LLMUpstreamError("The AI provider returned an unexpected error.")


class ExplodingLLMClient:
    model_name = "exploding-model"

    def generate(self, message: str) -> str:
        del message
        raise RuntimeError("boom")

    def stream_generate(self, message: str):
        del message
        raise RuntimeError("boom")


def test_ai_chat_maps_llm_timeout_to_504() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: TimeoutLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 504
    payload = response.json()
    assert payload["error_code"] == "LLM_TIMEOUT"
    assert payload["message"] == "LLM provider timed out"

    app.dependency_overrides.clear()


def test_ai_chat_maps_provider_unavailable_to_503() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: UnavailableLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 503
    payload = response.json()
    assert payload["error_code"] == "LLM_PROVIDER_UNAVAILABLE"
    assert payload["message"] == "LLM provider unavailable"

    app.dependency_overrides.clear()


def test_ai_chat_maps_upstream_error_to_502() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: UpstreamLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 502
    payload = response.json()
    assert payload["error_code"] == "LLM_UPSTREAM_ERROR"
    assert payload["message"] == "The AI provider returned an unexpected error."

    app.dependency_overrides.clear()


def test_ai_chat_unexpected_exception_uses_generic_500() -> None:
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: ExplodingLLMClient()

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/api/v1/ai/chat", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 500
    payload = response.json()
    assert payload["error_code"] == "internal_server_error"
    assert payload["message"] == "An internal server error occurred"

    app.dependency_overrides.clear()


def test_ai_chat_stream_failure_after_start_does_not_expose_internal_details() -> None:
    app = create_app()

    class BrokenStreamingLLMClient:
        model_name = "broken-stream-model"

        def generate(self, message: str) -> str:
            del message
            return "ignored"

        def stream_generate(self, message: str):
            yield "first"
            raise LLMProviderUnavailableError("The AI provider is unavailable.")

    app.dependency_overrides[get_llm_client] = lambda: BrokenStreamingLLMClient()

    client = TestClient(app)
    response = client.post("/api/v1/ai/chat/stream", json={"message": "hello"}, headers=auth_headers())

    assert response.status_code == 200
    lines = response.text.strip().splitlines()
    assert lines[0] == '{"message": "first", "model": "broken-stream-model"}'
    assert 'Internal' not in response.text
    assert 'Traceback' not in response.text
    assert 'boom' not in response.text
    assert 'The AI provider is unavailable.' in response.text

    app.dependency_overrides.clear()


def service_headers(user_id: str = "service-user") -> dict[str, str]:
    settings = get_settings()
    return {
        "X-Service-Api-Key": settings.service_api_key.get_secret_value(),
        "X-User-Id": user_id,
    }


def test_ai_chat_accepts_service_authentication(
    monkeypatch : pytest.MonkeyPatch,
) -> None:
    
    monkeypatch.setattr(
        "fastapi_vibe.providers.ollama_client.OllamaClient.generate",
        lambda self, message: "Service-authenticated response",
    )
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/ai/chat",
        headers=service_headers("dotnet-user-123"),
        json={"message": "Hello from .NET"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Service-authenticated response"


def test_ai_chat_rejects_invalid_service_api_key() -> None:
    headers = service_headers("dotnet-user-123")
    headers["X-Service-Api-Key"] = "invalid-key"

    app = create_app()
    client = TestClient(app)
    
    response = client.post(
        "/api/v1/ai/chat",
        headers=headers,
        json={"message": "Hello"},
    )

    assert response.status_code == 401


def test_ai_chat_requires_user_id_for_service_authentication() -> None:
    settings = get_settings()
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/ai/chat",
        headers={
            "X-Service-Api-Key": settings.service_api_key.get_secret_value(),
        },
        json={"message": "Hello"},
    )

    print(response.status_code)
    print(response.json())

    assert response.status_code == 400