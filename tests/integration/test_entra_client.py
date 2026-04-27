# Entra client integration tests.

from __future__ import annotations

import respx
from httpx import Response

from app.config import Settings
from app.integrations.aad_token_provider import AadTokenProvider
from app.integrations.entra_client import EntraClient
from app.models.common import AppFailure


def test_get_user_group_names_url_encodes_user_principal_name_and_reads_all_pages(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = EntraClient(Settings(graph_api_base_url="https://graph.microsoft.com/v1.0"))

    user_principal_name = "guest.user_contoso.com#EXT#@tenant.onmicrosoft.com"
    first_page_url = (
        "https://graph.microsoft.com/v1.0/users/"
        "guest.user_contoso.com%23EXT%23%40tenant.onmicrosoft.com/memberOf?$select=displayName"
    )
    second_page_url = "https://graph.microsoft.com/v1.0/users/page-2/memberOf?$select=displayName"

    with respx.mock(assert_all_called=True) as router:
        router.get(first_page_url).mock(
            return_value=Response(
                200,
                json={
                    "value": [{"displayName": "Finance Admins"}],
                    "@odata.nextLink": second_page_url,
                },
            )
        )
        router.get(second_page_url).mock(
            return_value=Response(200, json={"value": [{"displayName": "Product Owners"}]})
        )

        group_names = client.get_user_group_names(user_principal_name)

    assert group_names == ["Finance Admins", "Product Owners"]


def test_get_user_group_names_reports_graph_permission_failures_clearly(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = EntraClient(Settings(graph_api_base_url="https://graph.microsoft.com/v1.0"))

    with respx.mock(assert_all_called=True) as router:
        router.get("https://graph.microsoft.com/v1.0/users/alice%40contoso.com/memberOf?$select=displayName").mock(
            return_value=Response(
                403,
                json={
                    "error": {
                        "code": "Authorization_RequestDenied",
                        "message": "Insufficient privileges to complete the operation.",
                    }
                },
            )
        )

        try:
            client.get_user_group_names("alice@contoso.com")
        except AppFailure as error:
            assert error.failure_code == "ENTRA_GROUP_LOOKUP_FAILED"
            assert "Microsoft Graph denied access" in error.failure_message
            assert "User.Read.All" in error.failure_message
            assert "GroupMember.Read.All" in error.failure_message
        else:  # pragma: no cover - defensive assertion
            raise AssertionError("Expected AppFailure for insufficient Graph permissions.")
