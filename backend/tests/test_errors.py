import logging

from fastapi import HTTPException, status
from fastapi.testclient import TestClient

from fastapi_vibe.app import app, create_app


def test_health_endpoint_still_works() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_validation_error_returns_structured_envelope() -> None:
    test_app = create_app()

    from pydantic import BaseModel

    class Payload(BaseModel):
        name: str

    @test_app.post("/test/validation")
    def submit(payload: Payload) -> dict[str, str]:
        return {"name": payload.name}

    client = TestClient(test_app)
    response = client.post("/test/validation", json={})

    assert response.status_code == 422
    payload = response.json()
    assert payload["error_code"] == "validation_error"
    assert payload["message"] == "Request validation failed"
    assert isinstance(payload["details"], list)
    assert payload["details"]


def test_http_exception_preserves_status_and_headers() -> None:
    test_app = create_app()

    @test_app.get("/test/http-error")
    def http_error() -> None:
        raise HTTPException(
            status_code=status.HTTP_418_IM_A_TEAPOT,
            detail="teapot",
            headers={"X-Trace-Id": "abc-123"},
        )

    client = TestClient(test_app)
    response = client.get("/test/http-error")

    assert response.status_code == 418
    assert response.headers["X-Trace-Id"] == "abc-123"
    assert response.json()["error_code"] == "http_error"
    assert response.json()["message"] == "teapot"


def test_internal_server_error_is_generic_and_not_exposed() -> None:
    test_app = create_app()

    @test_app.get("/test/server-error")
    def server_error() -> None:
        raise RuntimeError("super-secret stack trace detail")

    client = TestClient(test_app, raise_server_exceptions=False)
    response = client.get("/test/server-error")

    assert response.status_code == 500
    payload = response.json()
    assert payload["error_code"] == "internal_server_error"
    assert payload["message"] == "An internal server error occurred"
    assert payload["details"] is None
    assert "super-secret stack trace detail" not in response.text


def test_request_id_is_generated_and_returned() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    request_id = response.headers.get("X-Request-ID")
    assert request_id
    assert len(request_id) >= 8


def test_supplied_request_id_is_preserved() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/health", headers={"X-Request-ID": "trace-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "trace-123"


def test_request_completion_logging_includes_request_metadata(caplog) -> None:
    client = TestClient(create_app())

    with caplog.at_level(logging.INFO, logger="fastapi_vibe.access"):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    request_id = response.headers["X-Request-ID"]
    assert any(record.name == "fastapi_vibe.access" and getattr(record, "request_id", None) == request_id for record in caplog.records)
    assert any(getattr(record, "path", None) == "/api/v1/health" for record in caplog.records)


def test_error_responses_include_request_id() -> None:
    test_app = create_app()

    @test_app.get("/test/error")
    def fail() -> None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="bad request")

    client = TestClient(test_app)
    response = client.get("/test/error", headers={"X-Request-ID": "trace-error"})

    assert response.status_code == 400
    assert response.headers["X-Request-ID"] == "trace-error"
    assert response.json()["message"] == "bad request"


def test_request_logs_do_not_leak_secrets(caplog) -> None:
    client = TestClient(create_app())

    with caplog.at_level(logging.INFO, logger="fastapi_vibe.access"):
        client.get(
            "/api/v1/health",
            headers={
                "Authorization": "Bearer super-secret-token",
                "X-Request-ID": "trace-secret",
            },
        )

    assert "super-secret-token" not in caplog.text
    assert "Authorization" not in caplog.text
