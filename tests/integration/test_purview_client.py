# Purview client integration tests.

from __future__ import annotations

import json

import respx
from httpx import Request, Response

from app.config import Settings
from app.integrations.aad_token_provider import AadTokenProvider
from app.integrations.purview_client import PurviewClient
from app.models.common import AppFailure


def test_get_classifications_reads_database_classification_from_entity_api(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))
    qualified_name = "mssql://server/database"

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_db"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName=mssql%3A%2F%2Fserver%2Fdatabase"
        ).mock(
            return_value=Response(
                200,
                json={
                    "entity": {
                        "classifications": [
                            {"typeName": "Aigovern.Database_Level"},
                        ]
                    }
                },
            )
        )

        classifications = client.get_classifications(qualified_name)

    assert classifications == ["Aigovern.Database_Level"]


def test_get_classifications_reads_table_classification_from_entity_api(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))
    qualified_name = "mssql://server/database/schema/Product"

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_table"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FProduct"
        ).mock(
            return_value=Response(
                200,
                json={
                    "entity": {
                        "classifications": [
                            {"typeName": "Aigovern.Product_Data"},
                        ]
                    }
                },
            )
        )

        classifications = client.get_classifications(qualified_name)

    assert classifications == ["Aigovern.Product_Data"]


def test_get_classifications_reads_column_classification_from_entity_api(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))
    qualified_name = "mssql://server/database/schema/Product#Email"

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_column"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FProduct%23Email"
        ).mock(
            return_value=Response(
                200,
                json={
                    "entity": {
                        "classifications": [
                            {"typeName": "Aigovern.Customer_Email"},
                        ]
                    }
                },
            )
        )

        classifications = client.get_classifications(qualified_name)

    assert classifications == ["Aigovern.Customer_Email"]


def test_get_classifications_falls_back_from_table_to_view_when_needed(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))
    qualified_name = "mssql://server/database/schema/vExample"

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_table"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FvExample"
        ).mock(return_value=Response(404, json={"errorCode": "ATLAS-404-00-005"}))
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_view"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FvExample"
        ).mock(
            return_value=Response(
                200,
                json={
                    "entity": {
                        "classifications": [
                            {"typeName": "Aigovern.View_Data"},
                        ]
                    }
                },
            )
        )

        classifications = client.get_classifications(qualified_name)

    assert classifications == ["Aigovern.View_Data"]


def test_get_classifications_returns_empty_when_entity_not_found(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_column"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FProduct%23Missing"
        ).mock(return_value=Response(404, json={"errorCode": "ATLAS-404-00-005"}))

        classifications = client.get_classifications("mssql://server/database/schema/Product#Missing")

    assert classifications == []


def test_get_classifications_raises_app_failure_on_http_error(monkeypatch) -> None:
    monkeypatch.setattr(AadTokenProvider, "acquire_token", lambda self, scope: "test-token")
    client = PurviewClient(Settings(purview_api_base_url="https://example.purview.azure.com"))

    with respx.mock(assert_all_called=True) as router:
        router.get(
            "https://example.purview.azure.com/datamap/api/atlas/v2/entity/uniqueAttribute/type/azure_sql_table"
            "?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName="
            "mssql%3A%2F%2Fserver%2Fdatabase%2Fschema%2FProduct"
        ).mock(
            return_value=Response(405, json={"error": {"code": "MethodNotAllowed"}})
        )

        try:
            client.get_classifications("mssql://server/database/schema/Product")
        except AppFailure as error:
            assert error.failure_code == "PURVIEW_LOOKUP_FAILED"
            assert error.failure_message == "Unable to resolve classification from Purview."
        else:  # pragma: no cover - defensive assertion
            raise AssertionError("Expected AppFailure when Purview returns a non-success status.")
