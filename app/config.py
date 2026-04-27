# Application settings.

from __future__ import annotations

import os
from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    mock_auth_enabled: bool = Field(default=False, alias="MOCK_AUTH_ENABLED")
    test_auth_mode: str = Field(default="mock", alias="TEST_AUTH_MODE")
    web_app_port: int = Field(default=8000, alias="WEB_APP_PORT")

    azure_tenant_id: str | None = Field(default=None, alias="AZURE_TENANT_ID")
    prod_azure_client_id: str | None = Field(default=None, alias="PROD_AZURE_CLIENT_ID")
    prod_azure_client_secret: str | None = Field(default=None, alias="PROD_AZURE_CLIENT_SECRET")
    azure_client_redirect_uri_test: str | None = Field(default=None, alias="AZURE_CLIENT_REDIRECT_URI_TEST")
    azure_client_redirect_uri_production: str | None = Field(default=None, alias="AZURE_CLIENT_REDIRECT_URI_PRODUCTION")
    oidc_callback_url_test: str | None = Field(default=None, alias="OIDC_CALLBACK_URL_TEST")
    oidc_callback_url_prod: str | None = Field(default=None, alias="OIDC_CALLBACK_URL_PROD")
    oidc_authority_url: str | None = Field(default=None, alias="OIDC_AUTHORITY_URL")
    oidc_scope: str = Field(default="openid profile email offline_access", alias="OIDC_SCOPE")
    oidc_userinfo_url: str = Field(default="https://graph.microsoft.com/oidc/userinfo", alias="OIDC_USERINFO_URL")
    session_secret: str | None = Field(default=None, alias="SESSION_SECRET")
    session_cookie_name: str = Field(default="aigovern_session", alias="SESSION_COOKIE_NAME")
    session_max_age_seconds: int = Field(default=3600, alias="SESSION_MAX_AGE_SECONDS")
    session_cookie_https_only_override: bool | None = Field(default=None, alias="SESSION_COOKIE_HTTPS_ONLY")

    sql_server: str | None = Field(default=None, alias="SQL_SERVER")
    sql_database: str | None = Field(default=None, alias="SQL_DATABASE")
    sql_driver: str = Field(default="ODBC Driver 18 for SQL Server", alias="SQL_DRIVER")
    sql_connection_string: str | None = Field(default=None, alias="SQL_CONNECTION_STRING")

    purview_account_name: str | None = Field(default=None, alias="PURVIEW_ACCOUNT_NAME")
    purview_api_base_url: str | None = Field(default=None, alias="PURVIEW_API_BASE_URL")
    graph_api_base_url: str = Field(default="https://graph.microsoft.com/v1.0", alias="GRAPH_API_BASE_URL")

    model_config = SettingsConfigDict(env_file=None, extra="ignore", populate_by_name=True)

    @property
    def is_test_runtime(self) -> bool:
        return self.app_env.lower() in {"test", "testing"}

    @property
    def mock_auth_allowed(self) -> bool:
        return self.mock_auth_enabled and self.is_test_runtime

    @property
    def is_production_like(self) -> bool:
        return self.app_env.lower() in {"prod", "production"}

    @property
    def oidc_redirect_uri(self) -> str | None:
        if self.is_production_like:
            return self.azure_client_redirect_uri_production or self.oidc_callback_url_prod
        return self.azure_client_redirect_uri_test or self.oidc_callback_url_test

    @property
    def oidc_callback_url(self) -> str | None:
        if self.is_production_like:
            return self.oidc_callback_url_prod or self.azure_client_redirect_uri_production
        return self.oidc_callback_url_test or self.azure_client_redirect_uri_test

    def _oidc_endpoint_url(self, endpoint: str) -> str | None:
        if not self.oidc_authority_url:
            return None

        parsed = urlsplit(self.oidc_authority_url.rstrip("/"))
        path = parsed.path.rstrip("/")

        if path.endswith("/authorize") or path.endswith("/token"):
            path = path.rsplit("/", 1)[0]

        if path.endswith("/oauth2/v2.0"):
            normalized_path = path
        elif path.endswith("/v2.0"):
            normalized_path = f"{path[:-len('/v2.0')]}/oauth2/v2.0"
        else:
            normalized_path = f"{path}/oauth2/v2.0" if path else "/oauth2/v2.0"

        return urlunsplit((parsed.scheme, parsed.netloc, f"{normalized_path}/{endpoint}", "", ""))

    @property
    def oidc_authorize_url(self) -> str | None:
        return self._oidc_endpoint_url("authorize")

    @property
    def oidc_token_url(self) -> str | None:
        return self._oidc_endpoint_url("token")

    @property
    def session_cookie_https_only(self) -> bool:
        if self.session_cookie_https_only_override is not None:
            return self.session_cookie_https_only_override
        return self.is_production_like


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings."""

    return Settings()
