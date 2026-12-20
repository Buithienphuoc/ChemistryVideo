"""Narration boundary. Tries engines in order and reports which one produced the audio.

edge-tts gives natural neural voices (needs internet). espeak-ng is an offline fallback.
A real deployment could put ElevenLabs / OpenAI TTS first in the chain.
"""
import asyncio
import shutil
from pathlib import Path

VOICE = "en-US-AriaNeural"


class TTSError(RuntimeError):
    pass


async def _edge(text: str, out: Path) -> None:
    import edge_tts  # imported lazily so the app still starts without it
    await asyncio.wait_for(edge_tts.Communicate(text, VOICE, rate="-5%").save(str(out)), timeout=30)


async def _espeak(text: str, out: Path) -> None:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise TTSError("espeak-ng not installed")
    proc = await asyncio.create_subprocess_exec(exe, "-v", "en-us", "-s", "150", "-w", str(out), text,
                                                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode != 0:
        raise TTSError(err.decode()[:200])


ENGINES = [("edge-tts", _edge, ".mp3"), ("espeak-ng", _espeak, ".wav")]


async def synthesize(text: str, out_stem: Path, retries: int = 2) -> tuple[Path, str]:
    errors = []
    for name, fn, ext in ENGINES:
        out = out_stem.with_suffix(ext)
        for attempt in range(1, retries + 1):
            try:
                await fn(text, out)
                if out.exists() and out.stat().st_size > 1000:
                    return out, name
                errors.append(f"{name}#{attempt}: empty audio")
            except Exception as e:  # noqa: BLE001 - every engine failure is recorded, then we fall back
                errors.append(f"{name}#{attempt}: {type(e).__name__}: {str(e)[:120]}")
            await asyncio.sleep(0.5 * attempt)
    raise TTSError("all TTS engines failed: " + " | ".join(errors))
