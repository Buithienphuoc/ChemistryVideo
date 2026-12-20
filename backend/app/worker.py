"""Async job runner: one asyncio queue, pipeline stages update job state as they go."""
import asyncio
import logging
import shutil
from pathlib import Path

from . import compose, render, topics, tts
from .models import JobStatus
from .store import JobStore

log = logging.getLogger("worker")
ARTIFACTS = Path(__file__).resolve().parent.parent / "artifacts"


class Worker:
    def __init__(self, store: JobStore, concurrency: int = 1) -> None:
        self.store = store
        self.queue: asyncio.Queue[str] = asyncio.Queue()
        self.concurrency = concurrency
        self._tasks: list[asyncio.Task] = []

    def start(self) -> None:
        ARTIFACTS.mkdir(exist_ok=True)
        self._tasks = [asyncio.create_task(self._loop()) for _ in range(self.concurrency)]

    async def stop(self) -> None:
        for t in self._tasks:
            t.cancel()

    async def submit(self, job_id: str) -> None:
        await self.queue.put(job_id)

    async def _loop(self) -> None:
        while True:
            job_id = await self.queue.get()
            try:
                await self.run(job_id)
            except Exception:  # noqa: BLE001
                log.exception("unexpected failure in job %s", job_id)
            finally:
                self.queue.task_done()

    def _fail(self, job_id: str, code: str, msg: str) -> None:
        log.warning("job %s failed: %s %s", job_id, code, msg)
        self.store.set_status(job_id, JobStatus.failed, note=code, error_code=code, error_message=msg)

    async def run(self, job_id: str) -> None:
        job = self.store.get(job_id)
        work = ARTIFACTS / job_id
        work.mkdir(parents=True, exist_ok=True)

        # 1. planning: resolve topic and get a validated script
        self.store.set_status(job_id, JobStatus.planning, progress=0.1)
        topic = topics.resolve(job.query)
        if topic is None:
            return self._fail(job_id, "unsupported_topic",
                              "Supported questions: " + "; ".join(t.example_query for t in topics.REGISTRY))
        scenes = topic.scenes  # <- an LLM-drafted script would be validated here, with this as fallback
        problems = topics.validate_script(scenes)
        if problems:
            return self._fail(job_id, "script_invalid", "; ".join(problems))
        self.store.set_status(job_id, JobStatus.planning, note=f"{len(scenes)} scenes", topic_id=topic.id, topic_title=topic.title)

        # 2. rendering
        self.store.set_status(job_id, JobStatus.rendering, progress=0.25)
        images = []
        try:
            for i, s in enumerate(scenes):
                images.append(await asyncio.to_thread(render.render_scene, s, i, len(scenes), topic.title, work / f"scene_{i}.png"))
        except Exception as e:  # noqa: BLE001
            return self._fail(job_id, "render_failed", str(e))
        shutil.copy(images[0], work / "thumbnail.png")

        # 3. narrating
        self.store.set_status(job_id, JobStatus.narrating, progress=0.45)
        audios, engines = [], set()
        try:
            for i, s in enumerate(scenes):
                path, engine = await tts.synthesize(s["narration"], work / f"scene_{i}")
                audios.append(path)
                engines.add(engine)
        except tts.TTSError as e:
            return self._fail(job_id, "tts_failed", str(e))

        # 4. composing
        self.store.set_status(job_id, JobStatus.composing, progress=0.65, tts_engine=", ".join(sorted(engines)))
        try:
            clips = [await compose.scene_clip(img, aud, work / f"clip_{i}.mp4") for i, (img, aud) in enumerate(zip(images, audios))]
            video = await compose.concat(clips, work / "video.mp4")
        except compose.ComposeError as e:
            return self._fail(job_id, "compose_failed", str(e))

        # 5. validating
        self.store.set_status(job_id, JobStatus.validating, progress=0.9)
        try:
            dur = await compose.validate(video)
        except compose.ComposeError as e:
            return self._fail(job_id, "validation_failed", str(e))
        self.store.set_status(job_id, JobStatus.completed, progress=1.0, duration_s=round(dur, 1))
