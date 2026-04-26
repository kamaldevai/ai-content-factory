"""
AI Content Factory - API Routes
FastAPI router setup
"""

from fastapi import APIRouter
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    auth,
    users,
    workflows,
    executions,
    content,
    integrations,
    prompts,
    dashboard,
    publish,
)

from app.core.config import settings

# Main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(workflows.router, prefix="/workflows", tags=["Workflows"])
api_router.include_router(executions.router, prefix="/executions", tags=["Executions"])
api_router.include_router(content.router, prefix="/content", tags=["Content"])
api_router.include_router(integrations.router, prefix="/integrations", tags=["Integrations"])
api_router.include_router(prompts.router, prefix="/prompts", tags=["Prompts"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(publish.router, prefix="/publish", tags=["Publish"])


def configure_cors(app):
    """Configure CORS"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )