"""
Pydantic models for API requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict, Any
from datetime import datetime
from enum import Enum


# ============== Enums ==============

class DiagramType(str, Enum):
    FLOWCHART = "flowchart"
    SEQUENCE = "sequence"
    ARCHITECTURE = "architecture"
    GENERIC = "generic"


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStage(str, Enum):
    PROMPTING = "prompting"
    RENDERING = "rendering"
    UPLOADING = "uploading"
    COMPLETED = "completed"
    FAILED = "failed"


class CreatedBy(str, Enum):
    SYSTEM = "system"
    USER = "user"


# ============== Request Models ==============

class CreateAnimationRequest(BaseModel):
    """Request body for POST /animations"""
    owner_id: str = Field(..., description="Owner identifier")
    input_text: str = Field(..., description="Plain text description of the animation")
    diagram_type: Optional[DiagramType] = Field(None, description="Type of diagram")
    category: Optional[str] = Field(None, description="Category for few-shot example selection")
    generate_video: bool = Field(True, description="Whether to generate video")
    engine: str = Field("manim", description="Animation engine (fixed to manim in v1)")
    model: Optional[str] = Field(None, description="LLM model to use")
    provider: Optional[str] = Field(None, description="LLM provider")


class CreateVersionRequest(BaseModel):
    """Request body for POST /jobs/{job_id}/versions"""
    feedback: str = Field(..., description="User feedback for code modification")
    generate_video: bool = Field(True, description="Whether to generate video")


class CreateExampleRequest(BaseModel):
    """Request body for POST /examples"""
    owner_id: str = Field(..., description="Owner identifier")
    input_text: str = Field(..., description="Example input text")
    manim_code: str = Field(..., description="Corresponding Manim code")
    diagram_type: str = Field(..., description="Type of diagram")
    category: str = Field(..., description="Category for grouping")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class UpdateExampleRequest(BaseModel):
    """Request body for PUT /examples/{example_id}"""
    input_text: Optional[str] = Field(None, description="Updated input text")
    manim_code: Optional[str] = Field(None, description="Updated Manim code")
    diagram_type: Optional[str] = Field(None, description="Updated diagram type")
    category: Optional[str] = Field(None, description="Updated category")
    description: Optional[str] = Field(None, description="Optional description")


class RenderManimCodeRequest(BaseModel):
    """Request body for POST /render - Direct Manim code rendering"""
    manim_code: str = Field(..., description="Complete Manim Python code to render")
    scene_name: Optional[str] = Field(None, description="Scene class name to render (auto-detected if not provided)")


class RenderManimCodeResponse(BaseModel):
    """Response for POST /render"""
    status: str = Field(..., description="Status of the render operation")
    video_url: Optional[str] = Field(None, description="URL to the rendered video")
    error: Optional[str] = Field(None, description="Error message if rendering failed")


# ============== Response Models ==============

class CreateAnimationResponse(BaseModel):
    """Response for POST /animations (202 Accepted)"""
    job_id: str
    version_id: str
    status: JobStatus
    created_at: datetime


class JobStatusResponse(BaseModel):
    """Response for GET /jobs/{job_id}"""
    job_id: str
    latest_version: str
    status: JobStatus
    current_stage: JobStage
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None


class JobListItem(BaseModel):
    """Single item in job list response"""
    job_id: str
    latest_version: str
    status: JobStatus
    diagram_type: Optional[str] = None
    created_at: datetime


class JobListResponse(BaseModel):
    """Response for GET /animations"""
    items: List[JobListItem]


class VersionListItem(BaseModel):
    """Single item in version list response"""
    version_id: str
    version_number: int
    created_by: CreatedBy
    status: JobStatus
    created_at: datetime


class VersionListResponse(BaseModel):
    """Response for GET /jobs/{job_id}/versions"""
    job_id: str
    items: List[VersionListItem]


class VersionDetailResponse(BaseModel):
    """Response for GET /jobs/{job_id}/versions/{version_id}"""
    job_id: str
    version_id: str
    version_number: int
    created_by: CreatedBy
    status: JobStatus
    manim_code: Optional[str] = None
    video_url: Optional[str] = None
    engine: str = "manim"
    created_at: datetime
    completed_at: Optional[datetime] = None


class CreateVersionResponse(BaseModel):
    """Response for POST /jobs/{job_id}/versions (202 Accepted)"""
    job_id: str
    version_id: str
    version_number: int
    status: JobStatus
    created_at: datetime


class ExampleResponse(BaseModel):
    """Response for POST /examples"""
    example_id: str
    status: str
    created_at: datetime


class ExampleListItem(BaseModel):
    """Single item in example list response"""
    example_id: str
    diagram_type: str
    category: str
    created_at: datetime


class ExampleListResponse(BaseModel):
    """Response for GET /examples"""
    items: List[ExampleListItem]


class ExampleDeleteResponse(BaseModel):
    """Response for DELETE /examples/{example_id}"""
    example_id: str
    status: str
    deleted_at: datetime


class VideoResponse(BaseModel):
    """Response for GET /jobs/{job_id}/video"""
    video_url: Optional[str] = None


# ============== LLM Output Model ==============

class ManimCodeOutput(BaseModel):
    """Structured output from LLM for Manim code generation"""
    scene_name: str = Field(description="Scene class name")
    filename: str = Field(description="Suggested python filename")
    code: str = Field(description="Complete runnable Manim code")
