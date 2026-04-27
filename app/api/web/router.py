# Web router.

from __future__ import annotations

from fastapi import APIRouter

from app.api.web.bootstrap import router as bootstrap_router
from app.api.web.policy import router as policy_router
from app.api.web.session import router as session_router

router = APIRouter(prefix="/api/web", tags=["web"])
router.include_router(session_router)
router.include_router(bootstrap_router)
router.include_router(policy_router)
