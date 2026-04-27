# Query visibility API tests.

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import FakePurviewClient, InMemoryVisibilityRepository


def test_query_visibility_returns_success_payload(app_factory) -> None:
    app = app_factory()
    client = TestClient(app)

    response = client.post(
        "/api/external/query-visibility",
        json={
            "QualifiedName": "sql://demo/Orders/Email",
            "UserPrincipalName": "alice@contoso.com",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"visibility": "Internal"}


def test_query_visibility_chooses_minimum_visibility_code_across_multiple_classifications(app_factory) -> None:
    app = app_factory(
        purview_client=FakePurviewClient(classifications=["Aigovern.Sales_Value", "aigovern.sales_data"]),
        visibility_repository=InMemoryVisibilityRepository(
            policy_rows=[
                {
                    "classification": "Aigovern.Sales_Value",
                    "entra_group_name": "financeadmins",
                    "visibility_code_id": 2,
                    "visibility": "MASK",
                },
                {
                    "classification": "aigovern.sales_data",
                    "entra_group_name": "financeadmins",
                    "visibility_code_id": 1,
                    "visibility": "ALLOW",
                },
            ]
        ),
    )
    client = TestClient(app)

    response = client.post(
        "/api/external/query-visibility",
        json={
            "QualifiedName": "sql://demo/Orders/Email",
            "UserPrincipalName": "alice@contoso.com",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"visibility": "ALLOW"}


def test_query_visibility_falls_back_to_no_classification_when_purview_returns_empty(app_factory) -> None:
    app = app_factory(
        purview_client=FakePurviewClient(classifications=[]),
        visibility_repository=InMemoryVisibilityRepository(
            policy_rows=[
                {
                    "classification": "no_classification",
                    "entra_group_name": "financeadmins",
                    "visibility_code_id": 4,
                    "visibility": "MASK",
                }
            ]
        ),
    )
    client = TestClient(app)

    response = client.post(
        "/api/external/query-visibility",
        json={
            "QualifiedName": "sql://demo/Orders/Email",
            "UserPrincipalName": "alice@contoso.com",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"visibility": "MASK"}


class ExplodingPurviewClient:
    """Purview client fake that raises runtime error."""

    def get_classifications(self, qualified_name: str) -> list[str]:
        raise RuntimeError("purview timeout")


def test_query_visibility_falls_back_to_no_classification_when_purview_call_fails(app_factory) -> None:
    app = app_factory(
        purview_client=ExplodingPurviewClient(),
        visibility_repository=InMemoryVisibilityRepository(
            policy_rows=[
                {
                    "classification": "no_classification",
                    "entra_group_name": "financeadmins",
                    "visibility_code_id": 4,
                    "visibility": "MASK",
                }
            ]
        ),
    )
    client = TestClient(app)

    response = client.post(
        "/api/external/query-visibility",
        json={
            "QualifiedName": "sql://demo/Orders/Email",
            "UserPrincipalName": "alice@contoso.com",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"visibility": "MASK"}
