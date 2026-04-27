# Frontend error flow tests.

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import InMemoryWebsiteLookupRepository


def test_unauthenticated_root_returns_login_gate(app_factory) -> None:
    client = TestClient(app_factory())

    response = client.get("/")

    assert response.status_code == 200
    assert 'id="login-banner"' in response.text
    assert 'href="/auth/login"' in response.text
    assert "Sign in to continue" in response.text


def test_login_failure_is_rendered_on_login_page(app_factory) -> None:
    client = TestClient(app_factory())

    response = client.get("/auth/callback?error=access_denied", follow_redirects=True)

    assert response.status_code == 200
    assert 'id="login-banner"' in response.text
    assert "Authentication failed: access_denied." in response.text


def test_authenticated_root_returns_main_shell(app_factory) -> None:
    client = TestClient(app_factory())
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.get("/")

    assert response.status_code == 200
    assert 'id="global-banner"' in response.text
    assert 'id="policy-banner"' in response.text
    assert 'data-policy-sort-key="classification"' in response.text
    assert 'data-policy-sort-key="entraGroupName"' in response.text
    assert 'data-policy-sort-key="visibilityCode"' in response.text
    assert "Sign in to continue" not in response.text


def test_invalid_session_returns_explicit_error_payload(app_factory, monkeypatch) -> None:
    client = TestClient(app_factory(mock_auth_enabled=True))
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    monkeypatch.setenv("MOCK_AUTH_ENABLED", "false")
    from app.config import get_settings

    get_settings.cache_clear()
    response = client.get("/api/web/session")

    assert response.status_code == 401
    assert response.json()["failureCode"] == "AUTH_SESSION_INVALID"


def test_bootstrap_failure_returns_explicit_error_payload(app_factory) -> None:
    repository = InMemoryWebsiteLookupRepository(bootstrap_failure=True)
    client = TestClient(app_factory(website_lookup_repository=repository))
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.get("/api/web/bootstrap")

    assert response.status_code == 500
    assert response.json()["failureCode"] == "BOOTSTRAP_LOAD_FAILED"
