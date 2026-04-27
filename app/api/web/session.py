# Session route.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_authenticated_session
from app.models.common import FailureResponse
from app.models.web.session import WebsiteSession

router = APIRouter()


@router.get(
    "/session",
    response_model=WebsiteSession,
    responses={401: {"model": FailureResponse}},
)
def get_session(session: WebsiteSession = Depends(get_authenticated_session)) -> WebsiteSession:
    """Return the authenticated website session."""

    return session
