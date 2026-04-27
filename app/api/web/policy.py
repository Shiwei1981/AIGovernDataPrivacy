# Policy routes.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models.common import AppFailure
from app.dependencies import get_authenticated_session, get_policy_service
from app.models.common import FailureResponse
from app.models.web.policy import CurrentPolicyResponse, PolicyUpdateCommand, PolicyUpdateResult

router = APIRouter()


@router.get(
    "/policy/current",
    response_model=CurrentPolicyResponse,
    responses={400: {"model": FailureResponse}, 401: {"model": FailureResponse}},
)
def get_current_policy(
    classification: str,
    entraGroupName: str,
    _session=Depends(get_authenticated_session),
    service=Depends(get_policy_service),
) -> CurrentPolicyResponse:
    """Return the current policy mapping."""

    try:
        return service.get_current_policy(classification, entraGroupName)
    except AppFailure:
        raise
    except Exception as error:
        raise AppFailure("POLICY_CURRENT_VALUE_INVALID", "Failed to load the current policy value.", 500) from error


@router.put(
    "/policy",
    response_model=PolicyUpdateResult,
    responses={400: {"model": FailureResponse}, 401: {"model": FailureResponse}, 500: {"model": FailureResponse}},
)
def update_policy(
    command: PolicyUpdateCommand,
    _session=Depends(get_authenticated_session),
    service=Depends(get_policy_service),
) -> PolicyUpdateResult:
    """Update a website policy mapping."""

    try:
        return service.update_policy(command)
    except AppFailure:
        raise
    except Exception as error:
        raise AppFailure("POLICY_UPDATE_FAILED", "Failed to update the target policy.", 500) from error
