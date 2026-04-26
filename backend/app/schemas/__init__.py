"""
AI Content Automation Factory - Pydantic Schemas
Request/Response validation models
"""

from datetime import datetime
from typing import Optional, List, Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ==================== Auth Schemas ====================

class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    id: UUID
    is_active: bool
    avatar_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[UUID] = None


# ==================== API Integration Schemas ====================

class APIIntegrationBase(BaseModel):
    provider: str = Field(..., description="openai, youtube, reddit, instagram")
    name: Optional[str] = None
    is_active: bool = True


class APIIntegrationCreate(APIIntegrationBase):
    api_key: str
    api_secret: Optional[str] = None
    additional_config: Optional[dict] = None


class APIIntegrationUpdate(BaseModel):
    name: Optional[str] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    additional_config: Optional[dict] = None
    is_active: Optional[bool] = None


class APIIntegrationResponse(APIIntegrationBase):
    id: UUID
    user_id: UUID
    last_validated: Optional[datetime] = None
    validation_status: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ValidateAPIKeyRequest(BaseModel):
    integration_id: UUID


# ==================== Workflow Schemas ====================

class WorkflowNode(BaseModel):
    id: str
    type: str  # script_generator, tts, image_gen, video_builder, publisher
    label: str
    position: dict = {"x": 0, "y": 0}
    config: dict = {}


class WorkflowEdge(BaseModel):
    id: str
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None


class WorkflowBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    nodes: List[dict] = []
    edges: List[dict] = []
    trigger_type: str = "manual"
    trigger_config: dict = {}


class WorkflowCreate(WorkflowBase):
    schedule_enabled: bool = False
    cron_expression: Optional[str] = None


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[List[dict]] = None
    edges: Optional[List[dict]] = None
    trigger_type: Optional[str] = None
    trigger_config: Optional[dict] = None
    schedule_enabled: Optional[bool] = None
    cron_expression: Optional[str] = None
    is_active: Optional[bool] = None


class WorkflowResponse(WorkflowBase):
    id: UUID
    user_id: UUID
    is_active: bool
    schedule_enabled: bool
    cron_expression: Optional[str] = None
    total_runs: int
    success_runs: int
    failed_runs: int
    last_run_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class WorkflowExecuteRequest(BaseModel):
    workflow_id: UUID
    input_data: Optional[dict] = None


# ==================== Workflow Execution Schemas ====================

class ExecutionResponse(BaseModel):
    id: UUID
    workflow_id: UUID
    status: str
    input_data: Optional[dict] = None
    output_data: Optional[dict] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Content Schemas ====================

class ContentBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    content_type: str = "script"


class ContentCreate(ContentBase):
    workflow_id: Optional[UUID] = None
    script_content: Optional[str] = None
    audio_file_path: Optional[str] = None
    image_file_paths: Optional[List[str]] = None


class ContentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    script_content: Optional[str] = None


class ContentResponse(ContentBase):
    id: UUID
    user_id: UUID
    workflow_id: Optional[UUID] = None
    
    audio_file_path: Optional[str] = None
    image_file_paths: Optional[List[str]] = None
    video_file_path: Optional[str] = None
    
    duration_seconds: Optional[float] = None
    file_size_mb: Optional[float] = None
    
    youtube_video_id: Optional[str] = None
    tiktok_video_id: Optional[str] = None
    instagram_reel_id: Optional[str] = None
    
    publish_status: str = "draft"
    published_at: Optional[datetime] = None
    
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Prompt Templates Schemas ====================

class PromptTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    prompt_template: str
    prompt_type: str = "script"
    category: Optional[str] = None


class PromptTemplateCreate(PromptTemplateBase):
    ab_test_enabled: bool = False
    ab_variant: Optional[str] = None


class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    prompt_template: Optional[str] = None
    is_active: Optional[bool] = None


class PromptTemplateResponse(PromptTemplateBase):
    id: UUID
    user_id: UUID
    version: int
    is_active: bool
    ab_test_enabled: bool
    ab_variant: Optional[str] = None
    times_used: int
    avg_quality_score: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Publish Schemas ====================

class PublishRequest(BaseModel):
    content_id: UUID
    platforms: List[str] = Field(..., description="youtube, tiktok, instagram")
    
    # Custom overrides
    title: Optional[str] = None
    description: Optional[str] = None
    hashtags: Optional[List[str]] = None
    
    # Schedule
    publish_at: Optional[datetime] = None


class PublishResponse(BaseModel):
    content_id: UUID
    platforms: dict = {}  # platform -> status
    
    job_ids: dict = {}  # platform -> task_id


# ==================== Dashboard Schemas ====================

class DashboardStats(BaseModel):
    total_workflows: int
    active_workflows: int
    total_content: int
    published_content: int
    
    today_executions: int
    today_success: int
    today_failed: int
    
    storage_used_mb: float
    storage_limit_mb: float
    
    api_integrations_count: int
    active_api_integrations: int


class SystemHealth(BaseModel):
    status: str  # healthy, degraded, unhealthy
    database: bool
    redis: bool
    celery: bool
    ffmpeg: bool
    
    uptime_seconds: int
    memory_usage_mb: float
    cpu_usage_percent: float


# ==================== Generic Response ====================

class Message(BaseModel):
    message: str


class ErrorDetail(BaseModel):
    detail: str
    field: Optional[str] = None


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int