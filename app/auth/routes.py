# Auth routes.

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.dependencies import get_settings_dependency, get_web_auth_service
from app.models.common import AppFailure, FailureResponse

router = APIRouter(tags=["auth"])


@router.get("/auth/login")
def login(
    request: Request,
    mock_user: str | None = None,
    display_name: str | None = None,
    auth_service=Depends(get_web_auth_service),
):
    """Start the website login flow."""

    redirect_target = auth_service.build_login_redirect(mock_user=mock_user, display_name=display_name)
    return RedirectResponse(url=redirect_target, status_code=302)


@router.get(
    "/auth/callback",
    responses={401: {"model": FailureResponse}},
)
def auth_callback(
    request: Request,
    mock: bool = False,
    code: str | None = None,
    user_principal_name: str | None = None,
    display_name: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
    auth_service=Depends(get_web_auth_service),
):
    """Handle the website auth callback."""

    if error:
        request.app.state.session_store.delete(request.session.get("session_id"))
        request.session.clear()
        failure_message = f"Authentication failed: {error_description or error}."
        query = urlencode({"authError": failure_message})
        return RedirectResponse(url=f"/?{query}", status_code=302)
    session = auth_service.build_session_from_callback(
        mock=mock,
        code=code,
        user_principal_name=user_principal_name,
        display_name=display_name,
    )
    request.session.clear()
    request.session["session_id"] = request.app.state.session_store.create(session)
    return RedirectResponse(url="/", status_code=302)


@router.get("/auth/logout")
def logout(request: Request):
    """Clear the session cookie."""

    request.app.state.session_store.delete(request.session.get("session_id"))
    request.session.clear()
    return JSONResponse({"message": "Signed out."})
