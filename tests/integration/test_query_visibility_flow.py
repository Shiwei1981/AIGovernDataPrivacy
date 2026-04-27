# Query visibility integration tests.

from __future__ import annotations

from datetime import timezone

from app.models.external.query_visibility import QueryVisibilityRequest
from app.services.external_query_visibility_service import ExternalQueryVisibilityService
from tests.conftest import FakeEntraClient, FakePurviewClient, InMemoryVisibilityRepository


def test_query_visibility_flow_normalizes_groups_and_picks_minimum_policy() -> None:
    repository = InMemoryVisibilityRepository()
    service = ExternalQueryVisibilityService(
        purview_client=FakePurviewClient(["PII"]),
        entra_client=FakeEntraClient(["Finance Admins", "finance-admins", "FINANCE.ADMINS"]),
        visibility_repository=repository,
    )

    response = service.execute(
        QueryVisibilityRequest(
            QualifiedName="sql://demo/Orders/Email",
            UserPrincipalName="alice@contoso.com",
        )
    )

    assert response.visibility == "Internal"
    assert len(repository.query_logs) == 1
    assert repository.query_logs[0]["normalized_group_names"] == ["financeadmins"]
    assert repository.query_logs[0]["logged_at"].tzinfo == timezone.utc


def test_query_visibility_flow_picks_minimum_visibility_across_multiple_classifications() -> None:
    repository = InMemoryVisibilityRepository(
        policy_rows=[
            {
                "classification": "Aigovern.Sales_Value",
                "entra_group_name": "servicesgroup",
                "visibility_code_id": 2,
                "visibility": "MASK",
            },
            {
                "classification": "aigovern.sales_data",
                "entra_group_name": "servicesgroup",
                "visibility_code_id": 1,
                "visibility": "ALLOW",
            },
        ]
    )
    service = ExternalQueryVisibilityService(
        purview_client=FakePurviewClient(["Aigovern.Sales_Value", "aigovern.sales_data"]),
        entra_client=FakeEntraClient(["ServicesGroup"]),
        visibility_repository=repository,
    )

    response = service.execute(
        QueryVisibilityRequest(
            QualifiedName="sql://demo/Orders/Amount",
            UserPrincipalName="services.user@contoso.com",
        )
    )

    assert response.visibility == "ALLOW"
    assert len(repository.query_logs) == 1
    assert repository.query_logs[0]["visibility"] == "ALLOW"
