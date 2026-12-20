import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import topics
from .models import CreateJobRequest, Job, JobOut
from .store import InMemoryJobStore
from .worker import ARTIFACTS, Worker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
store = InMemoryJobStore()
worker = Worker(store)


@asynccontextmanager
async def lifespan(_: FastAPI):
    worker.start()
    yield
    await worker.stop()


app = FastAPI(title="Chemistry Video Service", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:4200"], allow_methods=["*"], allow_headers=["*"])


def out(job: Job) -> JobOut:
    o = JobOut(**job.model_dump())
    if job.video_ready:
        o.video_url = f"/api/videos/{job.id}/video"
    if (ARTIFACTS / job.id / "thumbnail.png").exists():
        o.thumbnail_url = f"/api/videos/{job.id}/thumbnail"
    return o


@app.get("/api/topics")
def list_topics():
    return [{"id": t.id, "title": t.title, "subject": t.subject, "example_query": t.example_query} for t in topics.REGISTRY]


@app.post("/api/videos", response_model=JobOut, status_code=202)
async def create_video(req: CreateJobRequest):
    job = Job(id=uuid.uuid4().hex[:12], query=req.query.strip())
    store.add(job)
    await worker.submit(job.id)
    return out(job)


@app.get("/api/videos", response_model=list[JobOut])
def list_videos():
    return [out(j) for j in store.list()]


@app.get("/api/videos/{job_id}", response_model=JobOut)
def get_video(job_id: str):
    job = store.get(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    return out(job)


@app.get("/api/videos/{job_id}/video")
def download_video(job_id: str):
    job = store.get(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    if not job.video_ready:
        raise HTTPException(409, f"video not ready, status is {job.status.value}")
    return FileResponse(ARTIFACTS / job_id / "video.mp4", media_type="video/mp4", filename=f"{job_id}.mp4")


@app.get("/api/videos/{job_id}/thumbnail")
def thumbnail(job_id: str):
    p = ARTIFACTS / job_id / "thumbnail.png"
    if not p.exists():
        raise HTTPException(404, "no thumbnail yet")
    return FileResponse(p, media_type="image/png")


@app.get("/api/health")
def health():
    return {"ok": True, "queued": worker.queue.qsize()}
