# Application dependencies.

from __future__ import annotations

from fastapi import Depends, Request

from app.auth.dependencies import get_current_session
from app.config import Settings, get_settings
from app.services.external_mask_service import ExternalMaskService
from app.services.external_query_visibility_service import ExternalQueryVisibilityService
from app.services.web_auth_service import WebAuthService
from app.services.web_policy_service import WebPolicyService


def get_settings_dependency() -> Settings:
    """Return application settings."""

    return get_settings()


def get_query_visibility_service(request: Request) -> ExternalQueryVisibilityService:
    """Resolve the external visibility service."""

    return request.app.state.query_visibility_service


def get_mask_service(request: Request) -> ExternalMaskService:
    """Resolve the external mask service."""

    return request.app.state.mask_service


def get_web_auth_service(request: Request) -> WebAuthService:
    """Resolve the web auth service."""

    return request.app.state.web_auth_service


def get_website_lookup_repository(request: Request):
    """Resolve the website lookup repository."""

    return request.app.state.website_lookup_repository


def get_policy_service(request: Request) -> WebPolicyService:
    """Resolve the web policy service."""

    return request.app.state.web_policy_service


def get_authenticated_session(session=Depends(get_current_session)):
    """Pass through the authenticated session dependency."""

    return session
