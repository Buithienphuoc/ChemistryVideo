"""Job persistence boundary. Swap InMemoryJobStore for a database-backed store later."""
import threading
from typing import Optional, Protocol
from .models import Job, JobStatus, StatusEvent, now


class JobStore(Protocol):
    def add(self, job: Job) -> None: ...
    def get(self, job_id: str) -> Optional[Job]: ...
    def list(self) -> list[Job]: ...
    def set_status(self, job_id: str, status: JobStatus, note: str = "", **fields) -> Job: ...


class InMemoryJobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def add(self, job: Job) -> None:
        with self._lock:
            job.history.append(StatusEvent(status=job.status, at=job.created_at, note="created"))
            self._jobs[job.id] = job

    def get(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    def list(self) -> list[Job]:
        return sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)

    def set_status(self, job_id: str, status: JobStatus, note: str = "", **fields) -> Job:
        with self._lock:
            job = self._jobs[job_id]
            job.status = status
            job.updated_at = now()
            job.history.append(StatusEvent(status=status, at=job.updated_at, note=note))
            for k, v in fields.items():
                setattr(job, k, v)
            return job
