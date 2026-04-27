# Runtime settings tests.

from __future__ import annotations

from app.config import get_settings


def test_session_cookie_https_only_defaults_to_false_in_test(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.delenv("SESSION_COOKIE_HTTPS_ONLY", raising=False)
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.session_cookie_https_only is False


def test_oidc_urls_normalize_legacy_v2_authority(monkeypatch) -> None:
    monkeypatch.setenv("OIDC_AUTHORITY_URL", "https://login.microsoftonline.com/test-tenant/v2.0")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.oidc_authorize_url == "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/authorize"
    assert settings.oidc_token_url == "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/token"


def test_oidc_urls_accept_full_authorize_endpoint(monkeypatch) -> None:
    monkeypatch.setenv(
        "OIDC_AUTHORITY_URL",
        "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/authorize",
    )
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.oidc_authorize_url == "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/authorize"
    assert settings.oidc_token_url == "https://login.microsoftonline.com/test-tenant/oauth2/v2.0/token"


def test_session_cookie_https_only_defaults_to_true_in_production(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SESSION_COOKIE_HTTPS_ONLY", raising=False)
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.session_cookie_https_only is True


def test_session_cookie_https_only_can_be_overridden_by_env(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_COOKIE_HTTPS_ONLY", "false")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.session_cookie_https_only is False
