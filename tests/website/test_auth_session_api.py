# Website auth session tests.

from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta, timezone

import respx
from fastapi.testclient import TestClient
from httpx import Response

from app.models.web.session import WebsiteSession


def test_login_redirects_to_mock_callback_in_test_mode(app_factory) -> None:
    client = TestClient(app_factory())

    response = client.get("/auth/login", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"].startswith("/auth/callback?mock=1")


def test_callback_creates_session_cookie_and_session_api_returns_user(app_factory) -> None:
    client = TestClient(app_factory())

    callback = client.get(
        "/auth/callback",
        params={"mock": "1", "user_principal_name": "alice@contoso.com", "display_name": "Alice"},
        follow_redirects=False,
    )
    session_response = client.get("/api/web/session")
    session_cookie = client.cookies.get("aigovern_session")

    assert callback.status_code == 302
    assert session_cookie is not None
    assert "alice@contoso.com" not in session_cookie
    assert "Alice" not in session_cookie
    assert session_response.status_code == 200
    assert session_response.json()["userPrincipalName"] == "alice@contoso.com"
    assert session_response.json()["authSource"] == "mock"


def test_login_redirects_to_entra_authorize_endpoint_outside_test_mode(app_factory) -> None:
    client = TestClient(app_factory(mock_auth_enabled=False, app_env="development"))

    response = client.get("/auth/login", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"].startswith(
        "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/authorize?"
    )
    assert "response_type=code" in response.headers["location"]


def test_callback_exchanges_code_and_creates_entra_session(app_factory, monkeypatch) -> None:
    app = app_factory(mock_auth_enabled=False, app_env="development")

    def build_session_from_callback(**kwargs):
        assert kwargs["code"] == "sample-code"
        return WebsiteSession(
            userPrincipalName="entra.user@contoso.com",
            displayName="Entra User",
            groups=["Finance Admins"],
            expiresAt=datetime.now(timezone.utc) + timedelta(minutes=5),
            authSource="entra",
        )

    app.state.web_auth_service.build_session_from_callback = build_session_from_callback
    client = TestClient(app)

    callback = client.get("/auth/callback", params={"code": "sample-code"}, follow_redirects=False)
    session_response = client.get("/api/web/session")

    assert callback.status_code == 302
    assert session_response.status_code == 200
    assert session_response.json()["userPrincipalName"] == "entra.user@contoso.com"
    assert session_response.json()["authSource"] == "entra"


def test_callback_uses_normalized_entra_token_endpoint(app_factory) -> None:
    client = TestClient(app_factory(mock_auth_enabled=False, app_env="development"))

    with respx.mock(assert_all_called=True) as router:
        router.post("https://login.microsoftonline.com/test-tenant/oauth2/v2.0/token").mock(
            return_value=Response(200, json={"access_token": "sample-access-token", "expires_in": 300})
        )
        router.get("https://graph.microsoft.com/oidc/userinfo").mock(
            return_value=Response(
                200,
                json={
                    "preferred_username": "entra.user@contoso.com",
                    "name": "Entra User",
                    "groups": ["Finance Admins"],
                },
            )
        )

        callback = client.get("/auth/callback", params={"code": "sample-code"}, follow_redirects=False)

    session_response = client.get("/api/web/session")

    assert callback.status_code == 302
    assert session_response.status_code == 200
    assert session_response.json()["userPrincipalName"] == "entra.user@contoso.com"
    assert session_response.json()["authSource"] == "entra"


def test_callback_falls_back_to_id_token_claims_when_userinfo_lacks_upn(app_factory) -> None:
    client = TestClient(app_factory(mock_auth_enabled=False, app_env="development"))

    id_token_payload = _build_id_token(
        {
            "preferred_username": "entra.user@contoso.com",
            "name": "Entra User",
            "groups": ["Finance Admins"],
        }
    )

    with respx.mock(assert_all_called=True) as router:
        router.post("https://login.microsoftonline.com/test-tenant/oauth2/v2.0/token").mock(
            return_value=Response(
                200,
                json={
                    "access_token": "sample-access-token",
                    "id_token": id_token_payload,
                    "expires_in": 300,
                },
            )
        )
        router.get("https://graph.microsoft.com/oidc/userinfo").mock(
            return_value=Response(200, json={"sub": "opaque-subject", "name": "Entra User"})
        )

        callback = client.get("/auth/callback", params={"code": "sample-code"}, follow_redirects=False)

    session_response = client.get("/api/web/session")

    assert callback.status_code == 302
    assert session_response.status_code == 200
    assert session_response.json()["userPrincipalName"] == "entra.user@contoso.com"
    assert session_response.json()["displayName"] == "Entra User"


def test_callback_falls_back_to_stable_subject_when_login_name_is_missing(app_factory) -> None:
    client = TestClient(app_factory(mock_auth_enabled=False, app_env="development"))

    with respx.mock(assert_all_called=True) as router:
        router.post("https://login.microsoftonline.com/test-tenant/oauth2/v2.0/token").mock(
            return_value=Response(
                200,
                json={
                    "access_token": "sample-access-token",
                    "id_token": _build_id_token({"oid": "00000000-0000-0000-0000-000000000123"}),
                    "expires_in": 300,
                },
            )
        )
        router.get("https://graph.microsoft.com/oidc/userinfo").mock(
            return_value=Response(200, json={"sub": "opaque-subject"})
        )

        callback = client.get("/auth/callback", params={"code": "sample-code"}, follow_redirects=False)

    session_response = client.get("/api/web/session")

    assert callback.status_code == 302
    assert session_response.status_code == 200
    assert session_response.json()["userPrincipalName"] == "00000000-0000-0000-0000-000000000123"
    assert session_response.json()["displayName"] == "00000000-0000-0000-0000-000000000123"


def _build_id_token(payload: dict) -> str:
    header = _encode_jwt_segment({"alg": "none", "typ": "JWT"})
    body = _encode_jwt_segment(payload)
    return f"{header}.{body}."


def _encode_jwt_segment(payload: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("ascii").rstrip("=")
