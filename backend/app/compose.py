"""Video assembly + output quality gate (ffmpeg / ffprobe)."""
import asyncio
import json
from pathlib import Path


class ComposeError(RuntimeError):
    pass


async def _run(*args: str) -> str:
    proc = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await proc.communicate()
    if proc.returncode != 0:
        raise ComposeError(f"{args[0]} failed: {err.decode()[-400:]}")
    return out.decode()


async def probe(path: Path) -> dict:
    return json.loads(await _run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)))


async def audio_duration(path: Path) -> float:
    return float((await probe(path))["format"]["duration"])


async def scene_clip(image: Path, audio: Path, out: Path) -> Path:
    dur = await audio_duration(audio) + 0.8  # small pause after each scene
    fade_out = max(dur - 0.4, 0)
    await _run("ffmpeg", "-y", "-loop", "1", "-i", str(image), "-i", str(audio),
               "-filter_complex",
               f"[0:v]scale=1280:720,zoompan=z='min(zoom+0.0004,1.06)':d={int(dur * 25)}:s=1280x720:fps=25,"
               f"fade=t=in:st=0:d=0.4,fade=t=out:st={fade_out:.2f}:d=0.4,format=yuv420p[v];"
               f"[1:a]apad,atrim=0:{dur:.2f},aresample=44100[a]",
               "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "128k", "-ac", "2", str(out))
    return out


async def concat(clips: list[Path], out: Path) -> Path:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    await _run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out))
    return out


async def validate(path: Path, min_s: float = 20, max_s: float = 240) -> float:
    """Never hand a broken video to the learner."""
    if not path.exists() or path.stat().st_size < 50_000:
        raise ComposeError("video file missing or too small")
    info = await probe(path)
    kinds = {s["codec_type"] for s in info["streams"]}
    if not {"video", "audio"} <= kinds:
        raise ComposeError(f"missing streams, found {sorted(kinds)}")
    dur = float(info["format"]["duration"])
    if not min_s <= dur <= max_s:
        raise ComposeError(f"duration {dur:.1f}s outside {min_s}-{max_s}s")
    return dur
