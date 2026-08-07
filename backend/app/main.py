import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import socketio

from app.core.database import engine, Base
from app.core.sockets import sio
from app.services.scheduler import start_scheduler, stop_scheduler

from app.api.auth import router as auth_router
from app.api.donors import router as donors_router
from app.api.requests import router as requests_router
from app.api.donations import router as donations_router
from app.api.admin import router as admin_router
from app.api.emergency import router as emergency_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Start APScheduler background worker
    start_scheduler()
    
    yield
    
    # Stop APScheduler
    stop_scheduler()

fastapi_app = FastAPI(
    title="Blood Donor Network System",
    description="Real-time emergency blood donation request matching and verification system",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend accessibility
fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health endpoint
@fastapi_app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": "Blood Donor Network System"}

# Include API Routers
fastapi_app.include_router(auth_router)
fastapi_app.include_router(donors_router)
fastapi_app.include_router(requests_router)
fastapi_app.include_router(donations_router)
fastapi_app.include_router(admin_router)
fastapi_app.include_router(emergency_router)

# Serve Frontend static files & SPA fallback
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))

@fastapi_app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    if full_path.startswith("api") or full_path.startswith("health") or full_path.startswith("ws") or full_path.startswith("docs") or full_path.startswith("openapi"):
        raise HTTPException(status_code=404, detail="Not Found")
    
    target_file = os.path.join(frontend_dir, full_path.lstrip("/"))
    if full_path and os.path.exists(target_file) and os.path.isfile(target_file):
        return FileResponse(target_file)
    
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    
    return {"status": "ok", "message": "Backend API active"}

# Wrap FastAPI app with Socket.IO ASGI application wrapper for clean Socket.IO routing
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app, socketio_path="socket.io")
