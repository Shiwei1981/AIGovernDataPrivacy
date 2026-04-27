# Entra client integration.

from __future__ import annotations

from typing import Protocol
from urllib.parse import quote

import httpx

from app.config import Settings
from app.integrations.aad_token_provider import AadTokenProvider, GRAPH_RESOURCE_SCOPE
from app.models.common import AppFailure


class EntraClientProtocol(Protocol):
    """Entra client contract."""

    def get_user_group_names(self, user_principal_name: str) -> list[str]:
        """Return user group names."""


class EntraClient:
    """Runtime Entra client."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token_provider = AadTokenProvider(settings)

    def get_user_group_names(self, user_principal_name: str) -> list[str]:
        """Resolve group names from the configured Graph endpoint."""

        base_url = self._settings.graph_api_base_url
        if not base_url:
            raise AppFailure("ENTRA_GROUP_LOOKUP_FAILED", "Graph endpoint is not configured.", 500)
        encoded_user_principal_name = quote(user_principal_name, safe="")
        url = f"{base_url.rstrip('/')}/users/{encoded_user_principal_name}/memberOf?$select=displayName"
        access_token = self._token_provider.acquire_token(GRAPH_RESOURCE_SCOPE)
        headers = {"Authorization": f"Bearer {access_token}"}
        group_names: list[str] = []
        next_url: str | None = url

        with httpx.Client(timeout=10.0) as client:
            while next_url:
                response = client.get(next_url, headers=headers)
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as error:  # pragma: no cover - runtime failure path
                    raise self._build_group_lookup_failure(response) from error

                payload = response.json()
                items = payload.get("value", [])
                group_names.extend(str(item.get("displayName", "")) for item in items if item.get("displayName"))
                next_url = payload.get("@odata.nextLink")

        return group_names

    def _build_group_lookup_failure(self, response: httpx.Response) -> AppFailure:
        """Convert a Graph lookup failure into an actionable application error."""

        graph_error = self._extract_graph_error(response)
        graph_code = graph_error.get("code")
        graph_message = graph_error.get("message")

        if response.status_code == 401:
            return AppFailure(
                "ENTRA_GROUP_LOOKUP_FAILED",
                "Unable to resolve Entra group names because Microsoft Graph rejected the access token.",
                500,
            )

        if response.status_code == 403:
            return AppFailure(
                "ENTRA_GROUP_LOOKUP_FAILED",
                "Unable to resolve Entra group names because Microsoft Graph denied access. "
                "Grant the app Microsoft Graph application permissions such as User.Read.All and "
                "GroupMember.Read.All, or Directory.Read.All, and then grant admin consent.",
                500,
            )

        if response.status_code == 404:
            return AppFailure(
                "ENTRA_GROUP_LOOKUP_FAILED",
                "Unable to resolve Entra group names because the provided UserPrincipalName was not found.",
                500,
            )

        detail_parts = ["Unable to resolve Entra group names from Microsoft Graph."]
        if graph_code:
            detail_parts.append(f"Graph error code: {graph_code}.")
        if graph_message:
            detail_parts.append(f"Graph error message: {graph_message}")
        return AppFailure("ENTRA_GROUP_LOOKUP_FAILED", " ".join(detail_parts), 500)

    @staticmethod
    def _extract_graph_error(response: httpx.Response) -> dict[str, str]:
        """Extract the top-level Graph error details when available."""

        try:
            payload = response.json()
        except ValueError:
            return {}

        error = payload.get("error")
        if not isinstance(error, dict):
            return {}

        details: dict[str, str] = {}
        code = error.get("code")
        message = error.get("message")
        if isinstance(code, str) and code:
            details["code"] = code
        if isinstance(message, str) and message:
            details["message"] = message
        return details
