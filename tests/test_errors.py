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
