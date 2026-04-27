# Policy update API tests.

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import InMemoryPolicyRepository


def test_policy_update_enforces_unique_target_and_refreshes_rows(app_factory) -> None:
    client = TestClient(app_factory())
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.put(
        "/api/web/policy",
        json={
            "classification": "PII",
            "entraGroupName": "Finance Admins",
            "visibilityCode": "Restricted",
        },
    )

    assert response.status_code == 200
    assert response.json()["policyRows"][0]["visibilityCode"] == "Restricted"


def test_policy_update_returns_explicit_error_when_target_is_not_unique(app_factory) -> None:
    repository = InMemoryPolicyRepository()
    repository.policy_rows.append(
        {"id": "999", "classification_id": "1", "entra_group_id": "10", "visibility_code": "Restricted"}
    )
    client = TestClient(app_factory(policy_repository=repository))
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.put(
        "/api/web/policy",
        json={
            "classification": "PII",
            "entraGroupName": "Finance Admins",
            "visibilityCode": "Restricted",
        },
    )

    assert response.status_code == 400
    assert response.json()["failureCode"] == "POLICY_TARGET_NOT_UNIQUE"
