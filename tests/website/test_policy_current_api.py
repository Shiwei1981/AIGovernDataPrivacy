# Current policy API tests.

from __future__ import annotations

from fastapi.testclient import TestClient


def test_policy_current_returns_current_visibility_code(app_factory) -> None:
    client = TestClient(app_factory())
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.get(
        "/api/web/policy/current",
        params={"classification": "PII", "entraGroupName": "Finance Admins"},
    )

    assert response.status_code == 200
    assert response.json()["visibilityCode"] == "Internal"
