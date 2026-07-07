"""AI Lab – FastAPI application (Stage 3 unified app, Step 1)."""

from __future__ import annotations

import sys
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent.parent
STAGE3_ROOT = LAB_ROOT.parent
PROJECT_ROOT = STAGE3_ROOT.parent

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(STAGE3_ROOT))
sys.path.insert(0, str(LAB_ROOT))

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.routes.api import router

FRONTEND = LAB_ROOT / "frontend"

app = FastAPI(
    title="AI Lab",
    description="Stage 3 unified learning platform – Chat, RAG, Agents, Structured, MCP",
    version="0.1.0",
)

app.include_router(router)
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")
