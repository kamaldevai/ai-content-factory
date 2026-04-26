"""
AI Content Automation Factory - Database Models
SQLAlchemy models for the entire system
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey, 
    Enum, JSON, Float, TIMESTAMP, Index
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import UUID, ARRAY

import uuid

Base = declarative_base()


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    avatar_url = Column(Text)
    
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)
    
    # Relationships
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    workflows = relationship("Workflow", back_populates="user", cascade="all, delete-orphan")
    content = relationship("Content", back_populates="user", cascade="all, delete-orphan")
    api_integrations = relationship("APIIntegration", back_populates="user", cascade="all, delete-orphan")


class APIIntegration(Base):
    """Store API keys for external services"""
    __tablename__ = "api_integrations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    provider = Column(String(50), nullable=False)  # openai, youtube, reddit, instagram
    name = Column(String(100))
    
    encrypted_api_key = Column(Text, nullable=False)
    encrypted_api_secret = Column(Text)
    additional_config = Column(JSON)  # Store extra config
    
    is_active = Column(Boolean, default=True)
    last_validated = Column(DateTime)
    validation_status = Column(String(20))  # valid, invalid, pending
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="api_integrations")


class Workflow(Base):
    """Workflow definitions"""
    __tablename__ = "workflows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Workflow definition as JSON
    nodes = Column(JSON, nullable=False)  # List of nodes
    edges = Column(JSON)  # Connections between nodes
    
    # Trigger configuration
    trigger_type = Column(String(50), default="manual")  # manual, scheduled, event
    trigger_config = Column(JSON)  # Cron config or event config
    
    # Schedule
    is_active = Column(Boolean, default=True)
    schedule_enabled = Column(Boolean, default=False)
    cron_expression = Column(String(100))
    
    # Stats
    total_runs = Column(Integer, default=0)
    success_runs = Column(Integer, default=0)
    failed_runs = Column(Integer, default=0)
    last_run_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="workflows")
    executions = relationship("WorkflowExecution", back_populates="workflow", cascade="all, delete-orphan")


class WorkflowExecution(Base):
    """Workflow execution logs"""
    __tablename__ = "workflow_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    status = Column(String(50), default="pending")  # pending, running, success, failed, cancelled
    
    # Execution data
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    error_traceback = Column(Text)
    
    # Timing
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    duration_seconds = Column(Float)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workflow = relationship("Workflow", back_populates="executions")


class Content(Base):
    """Generated content (scripts, videos, etc)"""
    __tablename__ = "content"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"))
    
    title = Column(String(255))
    description = Column(Text)
    
    # Content types
    content_type = Column(String(50))  # script, audio, image, video
    
    # File paths
    script_content = Column(Text)
    audio_file_path = Column(Text)
    image_file_paths = Column(ARRAY(Text))
    video_file_path = Column(Text)
    thumbnail_path = Column(Text)
    
    # Metadata
    duration_seconds = Column(Float)  # Video/audio duration
    file_size_mb = Column(Float)
    resolution = Column(String(20))  # 1080x1920
    
    # Platform-specific
    youtube_video_id = Column(String(50))
    tiktok_video_id = Column(String(50))
    instagram_reel_id = Column(String(50))
    
    # Publishing status
    publish_status = Column(String(50))  # draft, publishing, published, failed
    published_at = Column(DateTime)
    platform_errors = Column(JSON)
    
    # Prompt used
    prompt_used = Column(Text)
    prompt_version = Column(Integer, default=1)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="content")


class PromptTemplate(Base):
    """Prompt templates for AI generation"""
    __tablename__ = "prompt_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Prompt content
    prompt_template = Column(Text, nullable=False)
    
    # Type and category
    prompt_type = Column(String(50))  # script, title, description, hashtag
    category = Column(String(100))
    
    # Versioning
    version = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    
    # A/B testing
    ab_test_enabled = Column(Boolean, default=False)
    ab_variant = Column(String(10))  # A or B
    
    # Stats
    times_used = Column(Integer, default=0)
    avg_quality_score = Column(Float)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ScheduledJob(Base):
    """Scheduled jobs for workflows"""
    __tablename__ = "scheduled_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name = Column(String(255))
    
    # Schedule
    cron_expression = Column(String(100), nullable=False)
    timezone = Column(String(50), default="UTC")
    
    # Config
    is_active = Column(Boolean, default=True)
    max_retries = Column(Integer, default=3)
    retry_delay_minutes = Column(Integer, default=5)
    
    # Stats
    total_runs = Column(Integer, default=0)
    success_runs = Column(Integer, default=0)
    failed_runs = Column(Integer, default=0)
    last_run_at = Column(DateTime)
    next_run_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SystemLog(Base):
    """System logs for debugging"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    level = Column(String(20), nullable=False)  # DEBUG, INFO, WARNING, ERROR
    message = Column(Text, nullable=False)
    
    # Context
    logger_name = Column(String(100))
    function_name = Column(String(100))
    file_path = Column(String(255))
    line_number = Column(Integer)
    
    # Extra data
    extra = Column(JSON)
    
    # User context (if applicable)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflows.id"))
    execution_id = Column(UUID(as_uuid=True), ForeignKey("workflow_executions.id"))
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


# Indexes for better performance
Index('idx_workflow_user', Workflow.user_id)
Index('idx_workflow_trigger', Workflow.trigger_type, Workflow.is_active)
Index('idx_content_user', Content.user_id, Content.created_at)
Index('idx_content_status', Content.publish_status)
Index('idx_execution_workflow', WorkflowExecution.workflow_id, WorkflowExecution.created_at)
Index('idx_log_created', SystemLog.created_at)
Index('idx_log_level', SystemLog.level)
Index('idx_log_user', SystemLog.user_id)