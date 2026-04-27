# Policy update integration tests.

from __future__ import annotations

from fastapi.testclient import TestClient


def test_policy_update_flow_refreshes_policy_rows(app_factory) -> None:
    app = app_factory()
    client = TestClient(app)
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    update_response = client.put(
        "/api/web/policy",
        json={
            "classification": "PII",
            "entraGroupName": "Finance Admins",
            "visibilityCode": "Restricted",
        },
    )
    bootstrap_response = client.get("/api/web/bootstrap")

    assert update_response.status_code == 200
    assert bootstrap_response.status_code == 200
    assert bootstrap_response.json()["policyRows"][0]["visibilityCode"] == "Restricted"
