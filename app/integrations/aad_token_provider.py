# Microsoft Entra token provider.

from __future__ import annotations

import httpx

from app.config import Settings
from app.models.common import AppFailure

SQL_RESOURCE_SCOPE = "https://database.windows.net/.default"
GRAPH_RESOURCE_SCOPE = "https://graph.microsoft.com/.default"
PURVIEW_RESOURCE_SCOPE = "https://purview.azure.net/.default"


class AadTokenProvider:
    """Acquire app tokens for downstream Microsoft services."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def acquire_token(self, scope: str) -> str:
        """Return an access token for the requested scope."""

        tenant_id = self._settings.azure_tenant_id
        client_id = self._settings.prod_azure_client_id
        client_secret = self._settings.prod_azure_client_secret
        if not tenant_id or not client_id or not client_secret:
            raise AppFailure(
                "AAD_CONFIGURATION_INVALID",
                "Microsoft Entra application credentials are not fully configured.",
                500,
            )

        token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
        response = httpx.post(
            token_url,
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "client_credentials",
                "scope": scope,
            },
            timeout=20.0,
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as error:  # pragma: no cover - runtime failure path
            raise AppFailure(
                "AAD_TOKEN_REQUEST_FAILED",
                "Failed to acquire Microsoft Entra access token.",
                500,
            ) from error
        payload = response.json()
        token = payload.get("access_token")
        if not token:
            raise AppFailure("AAD_TOKEN_REQUEST_FAILED", "Token response did not include an access token.", 500)
        return str(token)
