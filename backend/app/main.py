"""
AI Content Automation Factory - Main Application
FastAPI entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.core.celery import celery_app
from app.api import api_router
from app.api.middleware import setup_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting AI Content Factory...")
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created")
    
    # Test Redis connection
    try:
        from redis import Redis
        redis = Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT)
        redis.ping()
        print("✅ Redis connection OK")
    except Exception as e:
        print(f"⚠️ Redis connection failed: {e}")
    
    # Test FFmpeg
    import subprocess
    try:
        result = subprocess.run(
            [settings.FFMPEG_PATH, "-version"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("✅ FFmpeg available")
    except Exception:
        print("⚠️ FFmpeg not found")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="AI Content Automation Factory",
    description="Enterprise-grade AI video content automation platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "AI Content Automation Factory",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    from redis import Redis
    
    health_status = {
        "status": "healthy",
        "database": False,
        "redis": False,
        "celery": False,
        "ffmpeg": False
    }
    
    # Check database
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        health_status["database"] = True
    except:
        pass
    
    # Check Redis
    try:
        redis = Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT)
        redis.ping()
        health_status["redis"] = True
    except:
        pass
    
    # Check Celery
    try:
        i = celery_app.control.inspect()
        stats = i.stats()
        health_status["celery"] = stats is not None
    except:
        pass
    
    # Check FFmpeg
    import subprocess
    try:
        result = subprocess.run(
            [settings.FFMPEG_PATH, "-version"],
            capture_output=True
        )
        health_status["ffmpeg"] = result.returncode == 0
    except:
        pass
    
    # Overall status
    all_healthy = all([
        health_status["database"],
        health_status["redis"]
    ])
    health_status["status"] = "healthy" if all_healthy else "degraded"
    
    return health_status


@app.get("/api/dashboard/stats")
async def get_dashboard_stats():
    """Get dashboard statistics"""
    from sqlalchemy import func
    from app.models.database import (
        Workflow, WorkflowExecution, Content, User, APIIntegration
    )
    from datetime import datetime, timedelta
    
    with engine.connect() as conn:
        # Total counts
        total_workflows = conn.execute(
            func.count(Workflow.id)
        ).scalar() or 0
        
        active_workflows = conn.execute(
            func.count(Workflow.id).where(Workflow.is_active == True)
        ).scalar() or 0
        
        total_content = conn.execute(
            func.count(Content.id)
        ).scalar() or 0
        
        published_content = conn.execute(
            func.count(Content.id).where(Content.publish_status == "published")
        ).scalar() or 0
        
        # Today's executions
        today = datetime.utcnow().date()
        today_executions = conn.execute(
            func.count(WorkflowExecution.id).where(
                func.cast(WorkflowExecution.created_at, Date) == today
            )
        ).scalar() or 0
        
        today_success = conn.execute(
            func.count(WorkflowExecution.id).where(
                func.cast(WorkflowExecution.created_at, Date) == today,
                WorkflowExecution.status == "success"
            )
        ).scalar() or 0
        
        today_failed = conn.execute(
            func.count(WorkflowExecution.id).where(
                func.cast(WorkflowExecution.created_at, Date) == today,
                WorkflowExecution.status == "failed"
            )
        ).scalar() or 0
    
    return {
        "total_workflows": total_workflows,
        "active_workflows": active_workflows,
        "total_content": total_content,
        "published_content": published_content,
        "today_executions": today_executions,
        "today_success": today_success,
        "today_failed": today_failed
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)