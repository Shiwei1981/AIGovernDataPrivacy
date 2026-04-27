# Website auth service.

from __future__ import annotations

import base64
import json
from datetime import timedelta
from urllib.parse import urlencode

import httpx

from app.config import Settings
from app.data_access.sql_helpers import utc_now
from app.models.common import AppFailure
from app.models.web.session import WebsiteSession


class WebAuthService:
    """Handle website login and callback flows."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def build_login_redirect(self, mock_user: str | None = None, display_name: str | None = None) -> str:
        """Return the login redirect target."""

        if self._settings.mock_auth_allowed:
            query = urlencode(
                {
                    "mock": "1",
                    "user_principal_name": mock_user or "tester@contoso.com",
                    "display_name": display_name or "Test User",
                }
            )
            return f"/auth/callback?{query}"
        authorize_url = self._settings.oidc_authorize_url
        if not authorize_url or not self._settings.oidc_redirect_uri:
            raise AppFailure("OIDC_CONFIGURATION_INVALID", "OIDC settings are not configured.", 500)
        query = urlencode(
            {
                "client_id": self._settings.prod_azure_client_id or "",
                "response_type": "code",
                "redirect_uri": self._settings.oidc_redirect_uri,
                "scope": self._settings.oidc_scope,
            }
        )
        return f"{authorize_url}?{query}"

    def build_session_from_callback(
        self,
        *,
        mock: bool,
        code: str | None = None,
        user_principal_name: str | None,
        display_name: str | None,
        groups: list[str] | None = None,
    ) -> WebsiteSession:
        """Build a website session from callback input."""

        if mock:
            if not self._settings.mock_auth_allowed:
                raise AppFailure(
                    "MOCK_AUTH_UNAVAILABLE",
                    "Mock auth is available only during automated tests.",
                    500,
                )
            if not user_principal_name:
                raise AppFailure("AUTH_CALLBACK_FAILED", "Mock callback is missing user information.", 401)
            return WebsiteSession(
                userPrincipalName=user_principal_name,
                displayName=display_name or user_principal_name.split("@")[0],
                groups=groups or [],
                expiresAt=None,
                authSource="mock",
            )
        return self._exchange_oidc_code(code)

    def _exchange_oidc_code(self, code: str | None) -> WebsiteSession:
        """Exchange an OIDC authorization code and return a real user session."""

        if not code:
            raise AppFailure("AUTH_CALLBACK_FAILED", "OIDC callback did not include an authorization code.", 401)
        token_url = self._settings.oidc_token_url
        if (
            not token_url
            or not self._settings.oidc_callback_url
            or not self._settings.prod_azure_client_id
            or not self._settings.prod_azure_client_secret
        ):
            raise AppFailure("OIDC_CONFIGURATION_INVALID", "OIDC settings are not configured.", 500)

        with httpx.Client(timeout=20.0) as client:
            token_response = client.post(
                token_url,
                data={
                    "grant_type": "authorization_code",
                    "client_id": self._settings.prod_azure_client_id,
                    "client_secret": self._settings.prod_azure_client_secret,
                    "code": code,
                    "redirect_uri": self._settings.oidc_callback_url,
                    "scope": self._settings.oidc_scope,
                },
            )
            try:
                token_response.raise_for_status()
            except httpx.HTTPStatusError as error:
                raise AppFailure("AUTH_CALLBACK_FAILED", "OIDC code exchange failed.", 401) from error

            token_payload = token_response.json()
            token_claims = self._decode_jwt_claims(token_payload.get("id_token"))
            access_token = token_payload.get("access_token")
            if not access_token:
                raise AppFailure("AUTH_CALLBACK_FAILED", "OIDC token response was missing an access token.", 401)

            userinfo_response = client.get(
                self._settings.oidc_userinfo_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            try:
                userinfo_response.raise_for_status()
            except httpx.HTTPStatusError as error:
                raise AppFailure("AUTH_CALLBACK_FAILED", "Failed to retrieve user claims from Entra ID.", 401) from error

        claims = self._merge_claims(userinfo_response.json(), token_claims)
        user_principal_name = self._first_non_empty_claim(
            claims,
            "preferred_username",
            "email",
            "upn",
            "userPrincipalName",
            "preferredUsername",
            "unique_name",
            "oid",
            "sub",
        )
        if not user_principal_name:
            raise AppFailure("AUTH_CALLBACK_FAILED", "OIDC user claims were missing a user principal name.", 401)
        display_name = (
            self._first_non_empty_claim(claims, "name", "displayName")
            or self._build_display_name_from_claims(claims, user_principal_name)
        )
        expires_in = int(token_payload.get("expires_in") or self._settings.session_max_age_seconds)
        return WebsiteSession(
            userPrincipalName=str(user_principal_name),
            displayName=str(display_name),
            groups=[str(group) for group in claims.get("groups", []) if group],
            expiresAt=utc_now() + timedelta(seconds=expires_in),
            authSource="entra",
        )

    @staticmethod
    def _decode_jwt_claims(id_token: object) -> dict:
        if not isinstance(id_token, str):
            return {}

        token_parts = id_token.split(".")
        if len(token_parts) != 3:
            return {}

        payload_segment = token_parts[1]
        payload_segment += "=" * (-len(payload_segment) % 4)
        try:
            payload_bytes = base64.urlsafe_b64decode(payload_segment.encode("ascii"))
            payload = json.loads(payload_bytes.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            return {}

        return payload if isinstance(payload, dict) else {}

    @staticmethod
    def _merge_claims(*claim_sets: object) -> dict:
        merged_claims: dict = {}
        for claim_set in claim_sets:
            if isinstance(claim_set, dict):
                merged_claims.update(claim_set)
        return merged_claims

    @staticmethod
    def _first_non_empty_claim(claims: dict, *keys: str) -> str | None:
        for key in keys:
            value = claims.get(key)
            if isinstance(value, str):
                stripped_value = value.strip()
                if stripped_value:
                    return stripped_value
        return None

    @classmethod
    def _build_display_name_from_claims(cls, claims: dict, user_principal_name: str) -> str:
        given_name = cls._first_non_empty_claim(claims, "given_name", "givenName")
        family_name = cls._first_non_empty_claim(claims, "family_name", "familyName")
        if given_name and family_name:
            return f"{given_name} {family_name}"
        if given_name:
            return given_name
        if "@" in user_principal_name:
            return user_principal_name.split("@", 1)[0]
        return user_principal_name

    def session_payload(self, session: WebsiteSession) -> dict:
        """Serialize the session for storage."""

        payload = session.model_dump(mode="json")
        if session.expiresAt is None:
            payload["expiresAt"] = None
        return payload

    def expires_in_seconds(self) -> int:
        """Return cookie lifetime in seconds."""

        return int(timedelta(seconds=self._settings.session_max_age_seconds).total_seconds())
