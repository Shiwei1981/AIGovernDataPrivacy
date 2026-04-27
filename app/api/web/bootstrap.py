# Bootstrap route.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models.common import AppFailure
from app.dependencies import get_authenticated_session, get_website_lookup_repository
from app.models.common import FailureResponse
from app.models.web.bootstrap import WebsiteBootstrapPayload
from app.models.web.session import WebsiteSession

router = APIRouter()


@router.get(
    "/bootstrap",
    response_model=WebsiteBootstrapPayload,
    responses={401: {"model": FailureResponse}, 500: {"model": FailureResponse}},
)
def get_bootstrap(
    session: WebsiteSession = Depends(get_authenticated_session),
    repository=Depends(get_website_lookup_repository),
) -> WebsiteBootstrapPayload:
    """Return the website bootstrap payload."""

    try:
        return WebsiteBootstrapPayload(
            classifications=repository.list_classifications(),
            entraGroupNames=repository.list_entra_group_names(),
            visibilityCodes=repository.list_visibility_codes(),
            policyRows=repository.list_policy_rows(),
            currentUser=session,
        )
    except AppFailure:
        raise
    except Exception as error:
        raise AppFailure("BOOTSTRAP_LOAD_FAILED", "Failed to load bootstrap data.", 500) from error
