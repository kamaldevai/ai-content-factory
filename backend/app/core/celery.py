"""
AI Content Automation Factory - Celery Configuration
Task queue setup with Redis
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "ai_content_factory",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.content_workers",
        "app.workers.video_workers",
        "app.workers.publish_workers",
    ]
)

# Celery Configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Track task state
    task_track_started=settings.CELERY_TASK_TRACK_STARTED,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    
    # Worker settings
    worker_prefetch_multiplier=settings.CELERY_WORKER_PREFETCH_MULTIPLIER,
    worker_max_tasks_per_child=settings.CELERY_WORKER_MAX_TASKS_PER_CHILD,
    
    # Result backend settings
    result_expires=3600,
    result_extended=True,
    
    # Task routes
    task_routes={
        "app.workers.content_workers.*": {"queue": "content"},
        "app.workers.video_workers.*": {"queue": "video"},
        "app.workers.publish_workers.*": {"queue": "publish"},
    },
    
    # Beat schedule (for cron jobs)
    beat_schedule={
        # Clean old logs daily at 2 AM
        "cleanup-logs": {
            "task": "app.workers.system_workers.cleanup_logs",
            "schedule": crontab(hour=2, minute=0),
        },
        # Check scheduled workflows every 5 minutes
        "check-scheduled-workflows": {
            "task": "app.workers.system_workers.check_scheduled_workflows",
            "schedule": 300,  # 5 minutes
        },
        # Health check every minute
        "health-check": {
            "task": "app.workers.system_workers.health_check",
            "schedule": 60,
        },
    },
)

# Import tasks to register them
from app.workers import (
    content_workers,
    video_workers,
    publish_workers,
)


def get_task_status(task_id: str) -> dict:
    """Get task status"""
    task = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": task.state,
        "result": task.result if task.ready() else None,
        "ready": task.ready(),
        "successful": task.successful() if task.ready() else None,
    }