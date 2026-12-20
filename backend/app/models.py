from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    queued = "queued"
    planning = "planning"
    rendering = "rendering"
    narrating = "narrating"
    composing = "composing"
    validating = "validating"
    completed = "completed"
    failed = "failed"


STAGES = [s.value for s in JobStatus if s not in (JobStatus.completed, JobStatus.failed)]


def now() -> datetime:
    return datetime.now(timezone.utc)


class StatusEvent(BaseModel):
    status: JobStatus
    at: datetime
    note: str = ""


class Job(BaseModel):
    id: str
    query: str
    topic_id: Optional[str] = None
    topic_title: Optional[str] = None
    status: JobStatus = JobStatus.queued
    progress: float = 0.0
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    tts_engine: Optional[str] = None
    duration_s: Optional[float] = None
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)
    history: list[StatusEvent] = Field(default_factory=list)

    @property
    def video_ready(self) -> bool:
        return self.status == JobStatus.completed


class CreateJobRequest(BaseModel):
    query: str = Field(min_length=3, max_length=300)


class JobOut(Job):
    video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
