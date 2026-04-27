# Query visibility route.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_query_visibility_service
from app.models.common import FailureResponse
from app.models.external.query_visibility import QueryVisibilityRequest, QueryVisibilityResponse

router = APIRouter()


@router.post(
    "/query-visibility",
    response_model=QueryVisibilityResponse,
    responses={400: {"model": FailureResponse}, 500: {"model": FailureResponse}},
)
def query_visibility(
    payload: QueryVisibilityRequest,
    service=Depends(get_query_visibility_service),
) -> QueryVisibilityResponse:
    """Execute QueryVisibility."""

    return service.execute(payload)
