# Website runtime isolation tests.

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import ExplodingService


def test_website_runtime_does_not_call_external_api_services(app_factory) -> None:
    app = app_factory(query_visibility_service=ExplodingService(), mask_service=ExplodingService())
    client = TestClient(app)
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    session_response = client.get("/api/web/session")
    bootstrap_response = client.get("/api/web/bootstrap")

    assert session_response.status_code == 200
    assert bootstrap_response.status_code == 200
