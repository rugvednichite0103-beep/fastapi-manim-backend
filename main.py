"""
FastAPI Manim Animation API
Full-featured API for generating Manim animations using LLM.
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from typing import Optional

from config import get_settings
from models import (
    # Request models
    CreateAnimationRequest,
    CreateVersionRequest,
    CreateExampleRequest,
    UpdateExampleRequest,
    RenderManimCodeRequest,
    # Response models
    CreateAnimationResponse,
    JobStatusResponse,
    VersionListResponse,
    VersionListItem,
    VersionDetailResponse,
    CreateVersionResponse,
    ExampleResponse,
    ExampleListResponse,
    ExampleListItem,
    ExampleDeleteResponse,
    VideoResponse,
    RenderManimCodeResponse,
    # Enums
    JobStatus,
    JobStage,
    CreatedBy
)
from storage import storage
from llm_service import generate_manim_code, refine_manim_code
from renderer import render_manim_code
from s3_service import upload_to_s3, get_presigned_url


# Initialize settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Manim Animation API",
    description="API for generating Manim animations using LLM",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== Background Tasks ==============

async def process_animation_job(job_id: str, version_id: str, generate_video: bool = True):
    """Background task to process animation generation."""
    job = storage.get_job(job_id)
    version = storage.get_version(job_id, version_id)
    
    if not job or not version:
        print(f"Job or version not found: {job_id}/{version_id}")
        return
    
    try:
        # Update status to processing
        storage.update_job(job_id, status=JobStatus.PROCESSING, current_stage=JobStage.PROMPTING)
        storage.update_version(job_id, version_id, status=JobStatus.PROCESSING)
        
        # Get few-shot examples
        examples = storage.list_examples(job.owner_id, category=job.category, limit=3)
        
        # Generate code
        if version.feedback and version.manim_code:
            # Refinement based on feedback
            result = await refine_manim_code(
                current_code=version.manim_code,
                feedback=version.feedback,
                input_text=version.input_text,
                model=job.model,
                provider=job.provider,
                run_name=f"job_{job_id}_version_{version_id}"
            )
        else:
            # Initial generation
            result = await generate_manim_code(
                input_text=version.input_text,
                diagram_type=job.diagram_type.value if job.diagram_type else None,
                examples=examples,
                model=job.model,
                provider=job.provider,
                run_name=f"job_{job_id}_version_{version_id}"
            )
        
        if not result:
            storage.update_job(job_id, status=JobStatus.FAILED, current_stage=JobStage.FAILED)
            storage.update_version(job_id, version_id, status=JobStatus.FAILED)
            return
        
        # Save generated code
        storage.update_version(job_id, version_id, manim_code=result.code)
        
        video_url = None
        if generate_video:
            # Render video
            storage.update_job(job_id, current_stage=JobStage.RENDERING)
            
            success, video_path, error = await render_manim_code(
                code=result.code,
                scene_name=result.scene_name or "GeneratedScene"
            )
            
            if not success:
                print(f"Render failed: {error}")
                # Still mark as completed but without video
                storage.update_job(
                    job_id,
                    status=JobStatus.COMPLETED,
                    current_stage=JobStage.COMPLETED,
                    completed_at=datetime.utcnow()
                )
                storage.update_version(
                    job_id, version_id,
                    status=JobStatus.COMPLETED,
                    completed_at=datetime.utcnow()
                )
                return
            
            # Upload to S3
            storage.update_job(job_id, current_stage=JobStage.UPLOADING)
            
            object_key = f"animations/{job_id}/{version_id}/video.mp4"
            video_url = await upload_to_s3(video_path, object_key)
        
        # Mark as completed
        now = datetime.utcnow()
        storage.update_job(
            job_id,
            status=JobStatus.COMPLETED,
            current_stage=JobStage.COMPLETED,
            completed_at=now
        )
        storage.update_version(
            job_id, version_id,
            status=JobStatus.COMPLETED,
            video_url=video_url,
            completed_at=now
        )
        
    except Exception as e:
        print(f"Error processing job {job_id}: {e}")
        storage.update_job(job_id, status=JobStatus.FAILED, current_stage=JobStage.FAILED)
        storage.update_version(job_id, version_id, status=JobStatus.FAILED)


# ============== Animation Endpoints ==============

@app.post("/animations", response_model=CreateAnimationResponse, status_code=202)
async def create_animation(
    request: CreateAnimationRequest,
    background_tasks: BackgroundTasks
):
    """
    Create a new animation job with its initial version (v1).
    Returns 202 Accepted as the job is processed asynchronously.
    """
    # Create job and initial version
    job, version = storage.create_job(
        owner_id=request.owner_id,
        input_text=request.input_text,
        diagram_type=request.diagram_type,
        category=request.category,
        model=request.model,
        provider=request.provider
    )
    
    # Queue background processing
    background_tasks.add_task(
        process_animation_job,
        job.job_id,
        version.version_id,
        request.generate_video
    )
    
    return CreateAnimationResponse(
        job_id=job.job_id,
        version_id=version.version_id,
        status=version.status,
        created_at=version.created_at
    )


# ============== Direct Render Endpoint ==============

def extract_scene_name(code: str) -> str:
    """Extract scene class name from Manim code."""
    import re
    # Look for class definitions that inherit from Scene
    pattern = r'class\s+(\w+)\s*\([^)]*Scene[^)]*\)'
    matches = re.findall(pattern, code)
    if matches:
        return matches[0]
    return "GeneratedScene"


@app.post("/render", response_model=RenderManimCodeResponse)
async def render_manim_code_endpoint(request: RenderManimCodeRequest):
    """Render Manim code directly to video."""
    import uuid
    
    try:
        # Extract or use provided scene name
        scene_name = request.scene_name or extract_scene_name(request.manim_code)
        
        # Generate unique ID for this render
        render_id = str(uuid.uuid4())
        
        # Render the code
        success, video_path, error = await render_manim_code(
            code=request.manim_code,
            scene_name=scene_name
        )
        
        if not success:
            return RenderManimCodeResponse(
                status="failed",
                video_url=None,
                error=error or "Rendering failed"
            )
        
        # Upload to S3
        object_key = f"renders/{render_id}/video.mp4"
        video_url = await upload_to_s3(video_path, object_key)
        
        if not video_url:
            return RenderManimCodeResponse(
                status="failed",
                video_url=None,
                error="Failed to upload video to S3"
            )
        
        # Get a fresh pre-signed URL for access
        fresh_url = await get_presigned_url(object_key, expiration=3600)
        
        return RenderManimCodeResponse(
            status="success",
            video_url=fresh_url or video_url
        )
        
    except Exception as e:
        return RenderManimCodeResponse(
            status="failed",
            video_url=None,
            error=str(e)
        )


# ============== Job Endpoints ==============

@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get the current status of a job (latest version state).
    """
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobStatusResponse(
        job_id=job.job_id,
        latest_version=job.latest_version,
        status=job.status,
        current_stage=job.current_stage,
        created_at=job.created_at,
        updated_at=job.updated_at,
        completed_at=job.completed_at
    )


@app.get("/jobs/{job_id}/video", response_model=VideoResponse)
async def get_job_video(job_id: str, version_id: Optional[str] = Query(None, description="Version ID (defaults to latest)")):
    """
    Get the video URL for a job.
    Returns the video from the latest version by default, or specify a version_id.
    Generates a fresh pre-signed URL on each request (valid for 1 hour).
    """
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Use specified version or latest
    target_version_id = version_id or job.latest_version
    version = storage.get_version(job_id, target_version_id)
    
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Check if video is ready
    if version.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=404, 
            detail=f"Video not ready. Job status: {version.status.value}"
        )
    
    if not version.video_url:
        raise HTTPException(
            status_code=404, 
            detail="Video not generated for this job (generate_video=false)"
        )
    
    # Generate a fresh pre-signed URL
    object_key = f"animations/{job_id}/{target_version_id}/video.mp4"
    fresh_url = await get_presigned_url(object_key, expiration=3600)
    
    # Use fresh URL if available, otherwise fall back to stored URL
    video_url = fresh_url or version.video_url
    
    return VideoResponse(video_url=video_url)


# ============== Version Endpoints ==============

@app.get("/jobs/{job_id}/versions", response_model=VersionListResponse)
async def list_versions(job_id: str):
    """
    List all versions for a job.
    """
    versions = storage.list_versions(job_id)
    if versions is None:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return VersionListResponse(
        job_id=job_id,
        items=[
            VersionListItem(
                version_id=v.version_id,
                version_number=v.version_number,
                created_by=v.created_by,
                status=v.status,
                created_at=v.created_at
            )
            for v in versions
        ]
    )


@app.get("/jobs/{job_id}/versions/{version_id}", response_model=VersionDetailResponse)
async def get_version_details(job_id: str, version_id: str):
    """
    Get detailed information about a specific version.
    """
    version = storage.get_version(job_id, version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return VersionDetailResponse(
        job_id=version.job_id,
        version_id=version.version_id,
        version_number=version.version_number,
        created_by=version.created_by,
        status=version.status,
        manim_code=version.manim_code,
        video_url=version.video_url,
        engine=version.engine,
        created_at=version.created_at,
        completed_at=version.completed_at
    )


@app.post("/jobs/{job_id}/versions", response_model=CreateVersionResponse, status_code=202)
async def create_version(
    job_id: str,
    request: CreateVersionRequest,
    background_tasks: BackgroundTasks
):
    """
    Create a new version for an existing job (based on user feedback).
    Old versions remain untouched; full history is preserved.
    """
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Create new version
    version = storage.create_version(
        job_id=job_id,
        feedback=request.feedback,
        created_by=CreatedBy.USER
    )
    
    if not version:
        raise HTTPException(status_code=500, detail="Failed to create version")
    
    # Queue background processing
    background_tasks.add_task(
        process_animation_job,
        job_id,
        version.version_id,
        request.generate_video
    )
    
    return CreateVersionResponse(
        job_id=job_id,
        version_id=version.version_id,
        version_number=version.version_number,
        status=version.status,
        created_at=version.created_at
    )


# ============== Example Endpoints ==============

@app.post("/examples", response_model=ExampleResponse, status_code=201)
async def create_example(request: CreateExampleRequest):
    """
    Add a new few-shot example for prompt conditioning.
    """
    example = storage.create_example(
        owner_id=request.owner_id,
        input_text=request.input_text,
        manim_code=request.manim_code,
        diagram_type=request.diagram_type,
        category=request.category,
        metadata=request.metadata
    )
    
    return ExampleResponse(
        example_id=example.example_id,
        status="created",
        created_at=example.created_at
    )


@app.get("/examples", response_model=ExampleListResponse)
async def list_examples(
    owner_id: str = Query(..., description="Owner ID (required)"),
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: Optional[int] = Query(None, description="Limit number of results")
):
    """
    List few-shot examples for an owner.
    """
    examples = storage.list_examples(owner_id, category=category, limit=limit)
    
    return ExampleListResponse(
        items=[
            ExampleListItem(
                example_id=ex.example_id,
                diagram_type=ex.diagram_type,
                category=ex.category,
                created_at=ex.created_at
            )
            for ex in examples
        ]
    )


@app.put("/examples/{example_id}", response_model=ExampleResponse)
async def update_example(example_id: str, request: UpdateExampleRequest):
    """
    Update an existing example.
    """
    example = storage.update_example(
        example_id=example_id,
        input_text=request.input_text,
        manim_code=request.manim_code,
        diagram_type=request.diagram_type,
        category=request.category,
        description=request.description
    )
    
    if not example:
        raise HTTPException(status_code=404, detail="Example not found")
    
    return ExampleResponse(
        example_id=example.example_id,
        status="updated",
        created_at=example.created_at
    )


@app.delete("/examples/{example_id}", response_model=ExampleDeleteResponse)
async def delete_example(example_id: str):
    """
    Soft delete an example.
    """
    example = storage.delete_example(example_id)
    
    if not example:
        raise HTTPException(status_code=404, detail="Example not found")
    
    return ExampleDeleteResponse(
        example_id=example.example_id,
        status="deleted",
        deleted_at=example.deleted_at
    )


# ============== Health Check ==============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }


# ============== Main Entry Point ==============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
