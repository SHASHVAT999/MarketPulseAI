"""Admin API router package."""

from fastapi import APIRouter

from .auth import router as auth_router
from .graph import router as graph_router
from .intelligence import router as intelligence_router
from .metrics import router as metrics_router
from .reasoning import router as reasoning_router
from .replay import router as replay_router
from .sources import router as sources_router
from .system import router as system_router
from .validation import router as validation_router

router = APIRouter(prefix="/admin", tags=["admin"])

router.include_router(auth_router)
router.include_router(metrics_router)
router.include_router(graph_router)
router.include_router(intelligence_router)
router.include_router(reasoning_router)
router.include_router(validation_router)
router.include_router(replay_router)
router.include_router(sources_router)
router.include_router(system_router)
