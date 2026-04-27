# Mock auth helpers.

from __future__ import annotations

from app.config import Settings
from app.models.common import AppFailure


def ensure_mock_auth_available(settings: Settings) -> None:
    """Ensure mock auth can be used in the current runtime."""

    if not settings.mock_auth_enabled:
        raise AppFailure("MOCK_AUTH_DISABLED", "Mock auth is disabled.", 500)
    if not settings.is_test_runtime:
        raise AppFailure("MOCK_AUTH_UNAVAILABLE", "Mock auth is available only during automated tests.", 500)
