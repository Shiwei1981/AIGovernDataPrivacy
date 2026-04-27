# Mask route.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_mask_service
from app.models.common import FailureResponse
from app.models.external.mask import MaskRequest, MaskResponse

router = APIRouter()


@router.post(
    "/mask",
    response_model=MaskResponse,
    responses={400: {"model": FailureResponse}, 500: {"model": FailureResponse}},
)
def mask(payload: MaskRequest, service=Depends(get_mask_service)) -> MaskResponse:
    """Execute Mask."""

    return service.execute(payload)
