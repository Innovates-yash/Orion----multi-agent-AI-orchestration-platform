"""Main API router."""
from fastapi import APIRouter

from app.api.routes import auth, health, users, runs, memory, analytics, metrics

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(runs.router, tags=["runs"])
api_router.include_router(memory.router, tags=["memory"])
api_router.include_router(analytics.router, tags=["analytics"])
api_router.include_router(metrics.router, tags=["metrics"])
