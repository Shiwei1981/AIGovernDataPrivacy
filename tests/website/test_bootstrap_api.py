# Website bootstrap API tests.

from __future__ import annotations

from fastapi.testclient import TestClient


def test_bootstrap_returns_reference_data_for_authenticated_user(app_factory) -> None:
    client = TestClient(app_factory())
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.get("/api/web/bootstrap")

    assert response.status_code == 200
    payload = response.json()
    assert payload["currentUser"]["userPrincipalName"] == "alice@contoso.com"
    assert payload["classifications"][0]["classification"] == "PII"
    assert payload["policyRows"][0]["visibilityCode"] == "Internal"


def test_bootstrap_coerces_numeric_ids_from_real_db_rows(app_factory) -> None:
    class NumericIdLookupRepository:
        def list_classifications(self):
            return [{"id": 1, "classification": "PII"}]

        def list_entra_group_names(self):
            return [{"id": 10, "entraGroupName": "Finance Admins"}]

        def list_visibility_codes(self):
            return [{"id": 100, "visibilityCode": "Internal"}]

        def list_policy_rows(self):
            return [
                {
                    "classification": "PII",
                    "entraGroupName": "Finance Admins",
                    "visibilityCode": "Internal",
                }
            ]

    client = TestClient(app_factory(website_lookup_repository=NumericIdLookupRepository()))
    client.get("/auth/callback?mock=1&user_principal_name=alice@contoso.com", follow_redirects=False)

    response = client.get("/api/web/bootstrap")

    assert response.status_code == 200
    payload = response.json()
    assert payload["classifications"][0]["id"] == "1"
    assert payload["entraGroupNames"][0]["id"] == "10"
    assert payload["visibilityCodes"][0]["id"] == "100"
