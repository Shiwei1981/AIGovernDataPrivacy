# Purview client integration.

from __future__ import annotations

from typing import Protocol
from urllib.parse import quote, urlsplit

import httpx

from app.config import Settings
from app.integrations.aad_token_provider import AadTokenProvider, PURVIEW_RESOURCE_SCOPE
from app.models.common import AppFailure


class PurviewClientProtocol(Protocol):
    """Purview client contract."""

    def get_classifications(self, qualified_name: str) -> list[str]:
        """Return classifications for a qualified name."""


class PurviewClient:
    """Runtime Purview client."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token_provider = AadTokenProvider(settings)

    def get_classifications(self, qualified_name: str) -> list[str]:
        """Resolve classifications from the configured Purview endpoint."""

        base_url = self._settings.purview_api_base_url
        if not base_url and self._settings.purview_account_name:
            base_url = f"https://{self._settings.purview_account_name}.purview.azure.com"
        if not base_url:
            raise AppFailure("PURVIEW_LOOKUP_FAILED", "Purview endpoint is not configured.", 500)
        access_token = self._token_provider.acquire_token(PURVIEW_RESOURCE_SCOPE)
        with httpx.Client(timeout=10.0) as client:
            for entity_type in self._resolve_entity_type_candidates(qualified_name):
                response = client.get(
                    self._build_entity_url(base_url, entity_type, qualified_name),
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if response.status_code == 404:
                    continue
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as error:  # pragma: no cover - runtime failure path
                    raise AppFailure(
                        "PURVIEW_LOOKUP_FAILED",
                        "Unable to resolve classification from Purview.",
                        500,
                    ) from error
                return self._extract_classifications(response.json())
        return []

    def _resolve_entity_type_candidates(self, qualified_name: str) -> tuple[str, ...]:
        """Return candidate Purview entity types for the provided qualified name."""

        parsed = urlsplit(qualified_name)
        path_segments = [segment for segment in parsed.path.split("/") if segment]

        if parsed.fragment:
            return ("azure_sql_column",)
        if len(path_segments) == 1:
            return ("azure_sql_db",)
        if len(path_segments) == 2:
            return ("azure_sql_schema",)
        if len(path_segments) >= 3:
            return ("azure_sql_table", "azure_sql_view")
        return ()

    @staticmethod
    def _build_entity_url(base_url: str, entity_type: str, qualified_name: str) -> str:
        """Build the Purview entity lookup URL."""

        encoded_qualified_name = quote(qualified_name, safe="")
        return (
            f"{base_url.rstrip('/')}/datamap/api/atlas/v2/entity/uniqueAttribute/type/{entity_type}"
            f"?minExtInfo=true&ignoreRelationships=true&attr:qualifiedName={encoded_qualified_name}"
        )

    @staticmethod
    def _extract_classifications(payload: dict) -> list[str]:
        """Extract classification type names from an entity payload."""

        entity = payload.get("entity")
        if not isinstance(entity, dict):
            return []

        raw_classifications = entity.get("classifications") or []
        if not isinstance(raw_classifications, list):
            return []

        classifications: list[str] = []
        for item in raw_classifications:
            if not isinstance(item, dict):
                continue
            classification = item.get("typeName")
            if not isinstance(classification, str) or not classification:
                continue
            if classification not in classifications:
                classifications.append(classification)
        return classifications
