"""
In-memory storage for jobs, versions, and examples.
In production, replace with a proper database (PostgreSQL, MongoDB, etc.)
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from models import JobStatus, JobStage, CreatedBy, DiagramType
import uuid


@dataclass
class Version:
    """Represents a single version of an animation job."""
    version_id: str
    version_number: int
    job_id: str
    created_by: CreatedBy
    status: JobStatus
    input_text: str
    feedback: Optional[str] = None
    manim_code: Optional[str] = None
    video_url: Optional[str] = None
    engine: str = "manim"
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


@dataclass
class Job:
    """Represents an animation job with multiple versions."""
    job_id: str
    owner_id: str
    diagram_type: Optional[DiagramType]
    category: Optional[str]
    status: JobStatus
    current_stage: JobStage
    versions: Dict[str, Version] = field(default_factory=dict)
    latest_version: str = "v1"
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    # LLM Configuration
    model: Optional[str] = None
    provider: Optional[str] = None


@dataclass
class Example:
    """Represents a few-shot example for prompt conditioning."""
    example_id: str
    owner_id: str
    input_text: str
    manim_code: str
    diagram_type: str
    category: str
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    is_deleted: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = None


class Storage:
    """In-memory storage manager."""
    
    def __init__(self):
        self.jobs: Dict[str, Job] = {}
        self.examples: Dict[str, Example] = {}
    
    # ============== Job Operations ==============
    
    def create_job(
        self,
        owner_id: str,
        input_text: str,
        diagram_type: Optional[DiagramType],
        category: Optional[str],
        model: Optional[str],
        provider: Optional[str]
    ) -> tuple[Job, Version]:
        """Create a new job with its initial version (v1)."""
        job_id = str(uuid.uuid4())
        version_id = "v1"
        now = datetime.utcnow()
        
        # Create initial version
        version = Version(
            version_id=version_id,
            version_number=1,
            job_id=job_id,
            created_by=CreatedBy.SYSTEM,
            status=JobStatus.QUEUED,
            input_text=input_text,
            created_at=now
        )
        
        # Create job
        job = Job(
            job_id=job_id,
            owner_id=owner_id,
            diagram_type=diagram_type,
            category=category,
            status=JobStatus.QUEUED,
            current_stage=JobStage.PROMPTING,
            versions={version_id: version},
            latest_version=version_id,
            created_at=now,
            updated_at=now,
            model=model,
            provider=provider
        )
        
        self.jobs[job_id] = job
        return job, version
    
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID."""
        return self.jobs.get(job_id)
    
    def list_jobs(
        self,
        owner_id: str,
        status: Optional[JobStatus] = None,
        diagram_type: Optional[str] = None
    ) -> List[Job]:
        """List jobs for an owner with optional filters."""
        results = []
        for job in self.jobs.values():
            if job.owner_id != owner_id:
                continue
            if status and job.status != status:
                continue
            if diagram_type and (job.diagram_type is None or job.diagram_type.value != diagram_type):
                continue
            results.append(job)
        return results
    
    def update_job(
        self,
        job_id: str,
        status: Optional[JobStatus] = None,
        current_stage: Optional[JobStage] = None,
        latest_version: Optional[str] = None,
        completed_at: Optional[datetime] = None
    ) -> Optional[Job]:
        """Update job fields."""
        job = self.jobs.get(job_id)
        if not job:
            return None
        
        if status is not None:
            job.status = status
        if current_stage is not None:
            job.current_stage = current_stage
        if latest_version is not None:
            job.latest_version = latest_version
        if completed_at is not None:
            job.completed_at = completed_at
        
        job.updated_at = datetime.utcnow()
        return job
    
    # ============== Version Operations ==============
    
    def create_version(
        self,
        job_id: str,
        feedback: str,
        created_by: CreatedBy = CreatedBy.USER
    ) -> Optional[Version]:
        """Create a new version for an existing job."""
        job = self.jobs.get(job_id)
        if not job:
            return None
        
        # Get the latest version to copy input_text
        latest = job.versions.get(job.latest_version)
        if not latest:
            return None
        
        # Determine new version number
        version_number = len(job.versions) + 1
        version_id = f"v{version_number}"
        now = datetime.utcnow()
        
        version = Version(
            version_id=version_id,
            version_number=version_number,
            job_id=job_id,
            created_by=created_by,
            status=JobStatus.QUEUED,
            input_text=latest.input_text,
            feedback=feedback,
            manim_code=latest.manim_code,  # Start from previous code
            created_at=now
        )
        
        job.versions[version_id] = version
        job.latest_version = version_id
        job.status = JobStatus.QUEUED
        job.current_stage = JobStage.PROMPTING
        job.updated_at = now
        
        return version
    
    def get_version(self, job_id: str, version_id: str) -> Optional[Version]:
        """Get a specific version of a job."""
        job = self.jobs.get(job_id)
        if not job:
            return None
        return job.versions.get(version_id)
    
    def list_versions(self, job_id: str) -> Optional[List[Version]]:
        """List all versions for a job."""
        job = self.jobs.get(job_id)
        if not job:
            return None
        return sorted(job.versions.values(), key=lambda v: v.version_number)
    
    def update_version(
        self,
        job_id: str,
        version_id: str,
        status: Optional[JobStatus] = None,
        manim_code: Optional[str] = None,
        video_url: Optional[str] = None,
        completed_at: Optional[datetime] = None
    ) -> Optional[Version]:
        """Update version fields."""
        version = self.get_version(job_id, version_id)
        if not version:
            return None
        
        if status is not None:
            version.status = status
        if manim_code is not None:
            version.manim_code = manim_code
        if video_url is not None:
            version.video_url = video_url
        if completed_at is not None:
            version.completed_at = completed_at
        
        return version
    
    # ============== Example Operations ==============
    
    def create_example(
        self,
        owner_id: str,
        input_text: str,
        manim_code: str,
        diagram_type: str,
        category: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Example:
        """Create a new few-shot example."""
        example_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        example = Example(
            example_id=example_id,
            owner_id=owner_id,
            input_text=input_text,
            manim_code=manim_code,
            diagram_type=diagram_type,
            category=category,
            metadata=metadata,
            created_at=now,
            updated_at=now
        )
        
        self.examples[example_id] = example
        return example
    
    def get_example(self, example_id: str) -> Optional[Example]:
        """Get an example by ID."""
        example = self.examples.get(example_id)
        if example and not example.is_deleted:
            return example
        return None
    
    def list_examples(
        self,
        owner_id: str,
        category: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Example]:
        """List examples for an owner with optional filters."""
        results = []
        for example in self.examples.values():
            if example.is_deleted:
                continue
            if example.owner_id != owner_id:
                continue
            if category and example.category != category:
                continue
            results.append(example)
        
        # Sort by created_at descending
        results.sort(key=lambda e: e.created_at, reverse=True)
        
        if limit:
            results = results[:limit]
        
        return results
    
    def update_example(
        self,
        example_id: str,
        input_text: Optional[str] = None,
        manim_code: Optional[str] = None,
        diagram_type: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Example]:
        """Update example fields."""
        example = self.get_example(example_id)
        if not example:
            return None
        
        if input_text is not None:
            example.input_text = input_text
        if manim_code is not None:
            example.manim_code = manim_code
        if diagram_type is not None:
            example.diagram_type = diagram_type
        if category is not None:
            example.category = category
        if description is not None:
            example.description = description
        
        example.updated_at = datetime.utcnow()
        return example
    
    def delete_example(self, example_id: str) -> Optional[Example]:
        """Soft delete an example."""
        example = self.examples.get(example_id)
        if not example or example.is_deleted:
            return None
        
        example.is_deleted = True
        example.deleted_at = datetime.utcnow()
        return example


# Global storage instance
storage = Storage()
