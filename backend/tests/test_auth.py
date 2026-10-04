import pytest
from fastapi.testclient import TestClient

from fastapi_vibe.app import create_app
from fastapi_vibe.core.config import get_settings
from fastapi_vibe.core.security import decode_access_token


@pytest.fixture
def auth_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("AUTH_USERNAME", "demo-user")
    monkeypatch.setenv("AUTH_PASSWORD", "demo-pass")
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    get_settings.cache_clear()
    client = TestClient(create_app())
    yield client
    get_settings.cache_clear()


def test_auth_token_endpoint_issues_jwt(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/api/v1/auth/token",
        json={"username": "demo-user", "password": "demo-pass"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]

    claims = decode_access_token(payload["access_token"])
    assert claims["sub"] == "demo-user"


def test_auth_token_endpoint_rejects_bad_credentials(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/api/v1/auth/token",
        json={"username": "demo-user", "password": "wrong-password"},
    )

    assert response.status_code == 401
    payload = response.json()
    assert payload["error_code"] == "http_error"
    assert payload["message"] == "Invalid credentials"


def test_generated_token_can_be_used_for_protected_routes(auth_client: TestClient) -> None:
    token_response = auth_client.post(
        "/api/v1/auth/token",
        json={"username": "demo-user", "password": "demo-pass"},
    )
    access_token = token_response.json()["access_token"]

    response = auth_client.get(
        "/api/v1/system/info",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

def service_headers(user_id: str = "test-user") -> dict[str, str]:
    settings = get_settings()

    return {
        "X-Service-Api-Key": settings.service_api_key.get_secret_value(),
        "X-User-Id": user_id,
    }