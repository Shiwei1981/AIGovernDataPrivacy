# Mock auth mode tests.

from __future__ import annotations

from app.auth.mock_auth import ensure_mock_auth_available
from app.config import Settings
from app.models.common import AppFailure


def test_mock_auth_defaults_to_false(monkeypatch) -> None:
    monkeypatch.delenv("MOCK_AUTH_ENABLED", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    settings = Settings()

    assert settings.mock_auth_enabled is False
    assert settings.mock_auth_allowed is False


def test_mock_auth_can_be_enabled_for_test_runtime() -> None:
    settings = Settings(app_env="test", mock_auth_enabled=True)

    ensure_mock_auth_available(settings)
    assert settings.mock_auth_allowed is True


def test_mock_auth_is_unavailable_in_normal_runtime() -> None:
    settings = Settings(app_env="production", mock_auth_enabled=True)

    try:
        ensure_mock_auth_available(settings)
    except AppFailure as error:
        assert error.failure_code == "MOCK_AUTH_UNAVAILABLE"
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("Expected mock auth to be unavailable.")
