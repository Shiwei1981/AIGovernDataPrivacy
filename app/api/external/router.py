# External router.

from __future__ import annotations

from fastapi import APIRouter

from app.api.external.mask import router as mask_router
from app.api.external.query_visibility import router as query_visibility_router

router = APIRouter(prefix="/api/external", tags=["external"])
router.include_router(query_visibility_router)
router.include_router(mask_router)
