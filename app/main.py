# FastAPI application entry.

from __future__ import annotations

from html import escape
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api.external.router import router as external_router
from app.api.web.router import router as web_router
from app.auth.dependencies import get_current_session
from app.auth.routes import router as auth_router
from app.auth.session import install_session_middleware
from app.auth.session_store import InMemorySessionStore
from app.config import get_settings
from app.data_access.mask_repository import MaskRepository
from app.data_access.policy_update_repository import PolicyUpdateRepository
from app.data_access.visibility_repository import VisibilityRepository
from app.data_access.website_lookup_repository import WebsiteLookupRepository
from app.integrations.entra_client import EntraClient
from app.integrations.purview_client import PurviewClient
from app.integrations.sql_client import SqlConnectionFactory
from app.models.common import AppFailure, FailureResponse
from app.services.external_mask_service import ExternalMaskService
from app.services.external_query_visibility_service import ExternalQueryVisibilityService
from app.services.error_service import log_error
from app.services.web_auth_service import WebAuthService
from app.services.web_policy_service import WebPolicyService

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
LOGIN_TEMPLATE = (STATIC_DIR / "login.html").read_text(encoding="utf-8")


def render_login_page(auth_error: str | None = None) -> HTMLResponse:
    """Render the unauthenticated website entry page."""

    banner_class = "banner warning" if auth_error else "banner hidden"
    page = (
        LOGIN_TEMPLATE.replace("__LOGIN_BANNER_CLASS__", banner_class)
        .replace("__LOGIN_ERROR__", escape(auth_error or ""))
    )
    return HTMLResponse(content=page)


def create_app() -> FastAPI:
    """Create the FastAPI application."""

    settings = get_settings()
    app = FastAPI(title="AIGovernDataPrivacy", version="0.1.0")
    install_session_middleware(app, settings)
    app.state.session_store = InMemorySessionStore(settings.session_max_age_seconds)

    connection_factory = SqlConnectionFactory(settings)
    website_lookup_repository = WebsiteLookupRepository(connection_factory)
    policy_update_repository = PolicyUpdateRepository(connection_factory)

    app.state.query_visibility_service = ExternalQueryVisibilityService(
        purview_client=PurviewClient(settings),
        entra_client=EntraClient(settings),
        visibility_repository=VisibilityRepository(connection_factory),
    )
    app.state.mask_service = ExternalMaskService(mask_repository=MaskRepository(connection_factory))
    app.state.web_auth_service = WebAuthService(settings)
    app.state.website_lookup_repository = website_lookup_repository
    app.state.web_policy_service = WebPolicyService(policy_update_repository, website_lookup_repository)

    @app.exception_handler(AppFailure)
    async def app_failure_handler(request: Request, error: AppFailure) -> JSONResponse:
        log_error(
            f"{request.method} {request.url.path} failed with {error.failure_code}: {error.failure_message}"
        )
        return JSONResponse(
            status_code=error.status_code,
            content=FailureResponse(
                failureCode=error.failure_code,
                failureMessage=error.failure_message,
            ).model_dump(),
        )

    @app.get("/", include_in_schema=False, response_model=None)
    async def index(
        request: Request,
        auth_error: str | None = Query(default=None, alias="authError"),
    ) -> Response:
        try:
            get_current_session(request)
        except AppFailure as error:
            if error.failure_code == "AUTH_REQUIRED":
                return render_login_page(auth_error=auth_error)
            if error.failure_code == "AUTH_SESSION_INVALID":
                return render_login_page(auth_error=auth_error or error.failure_message)
            raise
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.include_router(auth_router)
    app.include_router(web_router)
    app.include_router(external_router)
    return app


app = create_app()
