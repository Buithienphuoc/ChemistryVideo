# ChemClips — AI chemistry explainer videos

A demo web app: a learner types a chemistry question, the backend turns it into a short
narrated explainer video in the background, and the page shows live progress until the
video is ready to watch or download.

- **Backend:** FastAPI, async job queue, Pillow scene renderer, TTS, ffmpeg
- **Frontend:** Angular 22 (standalone components, signals)

Supported questions (one curated lesson each):

1. How does the pH scale work?
2. Why do atoms form covalent bonds?
3. What is the difference between ionic and covalent bonding?

Anything else fails fast with `unsupported_topic`.

![Completed video](docs/1-completed.png)

Sample outputs are in [`samples/`](samples/). They were generated in an offline sandbox, so the voice is the
robotic espeak-ng fallback; on a normal internet connection the app uses the natural
`edge-tts` neural voice.

## Run it

Requirements: Python 3.11+, Node 20+, `ffmpeg` and `ffprobe` on PATH.
Optional offline voice: `espeak-ng`.

```bash
# backend (terminal 1)
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend (terminal 2)
cd frontend
npm install
npm start                        # http://localhost:4200, /api is proxied to :8000
```

API docs: http://localhost:8000/docs

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/topics` | Supported topics |
| POST | `/api/videos` | `{"query": "..."}` → job (202, status `queued`) |
| GET | `/api/videos` | All jobs, newest first |
| GET | `/api/videos/{id}` | One job: status, progress, history, errors |
| GET | `/api/videos/{id}/video` | The MP4 (409 until `completed`) |
| GET | `/api/videos/{id}/thumbnail` | First scene as PNG |

Job lifecycle: `queued → planning → rendering → narrating → composing → validating → completed`,
or `failed` with an `error_code` (`unsupported_topic`, `script_invalid`, `render_failed`,
`tts_failed`, `compose_failed`, `validation_failed`).

## How it works

```
backend/app/
  main.py      routes
  models.py    Job, JobStatus (pydantic)
  store.py     JobStore interface + in-memory implementation
  worker.py    asyncio queue, runs the pipeline and records every status change
  topics.py    topic registry: keywords + curated scene scripts + script quality gate
  render.py    deterministic Pillow templates (pH scale, atom diagrams, tables...)
  tts.py       edge-tts → espeak-ng fallback chain with retries
  compose.py   ffmpeg per-scene clips + concat, ffprobe output validation
```

- **Where AI plugs in:** `topics.py` holds reviewed scripts in a fixed scene schema. An LLM
  can draft scripts in the same schema; `validate_script` gates them and the curated script
  is the fallback. Visuals stay template-driven so they are always readable and correct.
- **Reliability:** each stage has its own failure code, TTS retries then falls back to
  another engine, and the final MP4 is checked with ffprobe (video + audio streams,
  sane duration) before the job is marked `completed`.
- **New topics:** add a `Topic` to `REGISTRY` (and a new scene type in `render.py` if needed).

## Tests

```bash
cd backend && pytest -q
cd frontend && npx ng test --watch=false
```
