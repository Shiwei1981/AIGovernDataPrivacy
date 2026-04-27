# Auth dependencies.

from __future__ import annotations

from fastapi import Request

from app.config import get_settings
from app.models.common import AppFailure
from app.models.web.session import WebsiteSession


def get_current_session(
    request: Request,
) -> WebsiteSession:
    """Return the authenticated website session."""

    settings = get_settings()
    session_id = request.session.get("session_id")
    if session_id is None:
        raise AppFailure("AUTH_REQUIRED", "Authentication is required.", 401)
    session = request.app.state.session_store.get(session_id)
    if session is None:
        request.session.clear()
        raise AppFailure("AUTH_SESSION_INVALID", "The website session is missing or expired.", 401)
    if session.authSource == "mock" and not settings.mock_auth_allowed:
        request.app.state.session_store.delete(session_id)
        request.session.clear()
        raise AppFailure("AUTH_SESSION_INVALID", "Mock session is not valid in the current runtime.", 401)
    return session
