"""API routes — delegates to step classes via registry."""

from fastapi import APIRouter

from backend.registry import get_features, get_ready_step, register_all_routes

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok", "app": "AI Lab", "step": get_ready_step()}


@router.get("/features")
def list_features():
    return {"features": get_features()}


register_all_routes(router)
