# Session middleware setup.

from __future__ import annotations

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.config import Settings


def install_session_middleware(app: FastAPI, settings: Settings) -> None:
    """Install the shared session middleware."""

    if not settings.session_secret:
        raise RuntimeError("SESSION_SECRET must be provided through environment variables.")

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie=settings.session_cookie_name,
        max_age=settings.session_max_age_seconds,
        same_site="lax",
        https_only=settings.session_cookie_https_only,
    )
