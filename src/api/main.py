"""FastAPI application for AgentFlow AI multi-agent platform."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.database.connection import init_db, close_db
from src.api.routes.tasks import router as tasks_router
from src.api.routes.documents import router as documents_router
from src.api.routes.metrics import router as metrics_router
from src.api.websocket import websocket_endpoint


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: initializes database on startup and disposes on shutdown."""
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="AgentFlow AI",
    description="Multi-Agent Research & Decision Intelligence Platform with LangGraph Orchestration",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Security Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(tasks_router)
app.include_router(documents_router)
app.include_router(metrics_router)

# Mount Static Frontend Files
STATIC_DIR = Path(__file__).parent.parent / "frontend" / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", summary="Serve Frontend Dashboard")
async def serve_dashboard():
    """Serve enterprise dashboard UI."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "AgentFlow AI API is running. Access /docs for OpenAPI specs."}


@app.get("/health", summary="Health Check Endpoint")
async def health_check() -> dict[str, str]:
    """Health check endpoint for Docker container orchestration and load balancers."""
    return {"status": "healthy", "service": "AgentFlow AI"}


@app.websocket("/ws/tasks/{task_id}")
async def ws_task_updates(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for real-time task status updates and agent logs."""
    await websocket_endpoint(websocket, task_id)