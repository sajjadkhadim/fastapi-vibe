import pytest
from fastapi.testclient import TestClient

from fastapi_vibe.app import create_app
from fastapi_vibe.core.config import APPLICATION_NAME, APPLICATION_VERSION, get_settings


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    get_settings.cache_clear()
    return TestClient(create_app())


def test_system_info_returns_application_metadata(client: TestClient) -> None:
    response = client.get("/api/v1/system/info")

    assert response.status_code == 200
    assert response.json() == {
        "application_name": APPLICATION_NAME,
        "application_version": APPLICATION_VERSION,
        "environment": "development",
    }


def test_openapi_title_and_version_match_system_info(client: TestClient) -> None:
    system_info = client.get("/api/v1/system/info").json()
    openapi = client.get("/openapi.json").json()

    assert openapi["info"]["title"] == system_info["application_name"]
    assert openapi["info"]["version"] == system_info["application_version"]
    assert system_info["application_name"] == "fastapi-vibe"
    assert system_info["application_version"] == "0.1.0"


def test_system_info_uses_environment_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "staging")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        response = client.get("/api/v1/system/info")

        assert response.status_code == 200
        assert response.json()["environment"] == "staging"
    finally:
        get_settings.cache_clear()
