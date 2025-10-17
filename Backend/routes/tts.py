# routes/tts.py (additions)
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from pathlib import Path
import edge_tts, uuid, json, time, traceback, os

from pydub import AudioSegment

from settings import MEDIA_DIR
from utils.security import require_user
from pydub import AudioSegment
from pydub.utils import which
import os

# Resolve ffmpeg/ffprobe — prefer PATH, else fallback to a known location
FFMPEG_BIN = which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
FFPROBE_BIN = which("ffprobe") or r"C:\ffmpeg\bin\ffprobe.exe"

AudioSegment.converter = FFMPEG_BIN
AudioSegment.ffmpeg = FFMPEG_BIN
AudioSegment.ffprobe = FFPROBE_BIN

print(f"[FFMPEG] ffmpeg={AudioSegment.converter} exists={os.path.exists(AudioSegment.converter)}")
print(f"[FFMPEG] ffprobe={AudioSegment.ffprobe} exists={os.path.exists(AudioSegment.ffprobe)}")


router = APIRouter()

SESSIONS_DIR = (MEDIA_DIR / "sessions").resolve()
CHUNKS_DIR = (MEDIA_DIR / "chunks").resolve()
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

def _session_json_path(session_id: str) -> Path:
    return SESSIONS_DIR / f"{session_id}.json"

def _load_session(session_id: str) -> dict:
    p = _session_json_path(session_id)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"session_id": session_id, "created_at": datetime.utcnow().isoformat(), "chunks": []}

def _save_session(meta: dict) -> None:
    p = _session_json_path(meta["session_id"])
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- 2A) Append a bot turn as an MP3 chunk ----------
class TTSAppendReq(BaseModel):
    session_id: str = Field(..., min_length=3)
    text: str = Field(..., min_length=1)
    voice: Optional[str] = "en-US-AriaNeural"  # any Edge voice

@router.post("/tts-session-append", tags=["tts"])
async def tts_session_append(req: TTSAppendReq, user=Depends(require_user)):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty text")
    session_id = req.session_id.strip()
    if not session_id:
        raise HTTPException(status_code=400, detail="Empty session_id")

    # deterministic folder structure, debug-friendly filenames
    ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    filename = f"{session_id}_{ts}_{uuid.uuid4().hex[:8]}.mp3"
    chunk_path = CHUNKS_DIR / filename

    print(f"[TTS APPEND] START session={session_id} voice={req.voice} len={len(text)} -> {chunk_path}")
    t0 = time.perf_counter()
    try:
        comm = edge_tts.Communicate(text=text, voice=req.voice)
        await comm.save(str(chunk_path))
    except Exception as e:
        print(f"[TTS APPEND] ERROR: {e!r}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

    dt = time.perf_counter() - t0
    exists = chunk_path.exists()
    size = chunk_path.stat().st_size if exists else 0
    print(f"[TTS APPEND] DONE wrote={exists} size={size}B elapsed={dt:.2f}s path={chunk_path}")

    # update session manifest
    meta = _load_session(session_id)
    meta["chunks"].append({
        "filename": filename,
        "disk_path": str(chunk_path),
        "url": f"/media/chunks/{filename}",
        "size": size,
        "created_at": datetime.utcnow().isoformat()
    })
    _save_session(meta)

    return {
        "session_id": session_id,
        "chunk": meta["chunks"][-1],
        "total_chunks": len(meta["chunks"]),
        "manifest_url": f"/media/sessions/{session_id}.json"
    }

# ---------- 2B) Finalize: stitch all chunks into a single conversation MP3 ----------
class TTSFinalizeReq(BaseModel):
    session_id: str = Field(..., min_length=3)
    # optional output name if you want custom
    out_name: Optional[str] = None

@router.post("/tts-session-finalize", tags=["tts"])
def tts_session_finalize(req: TTSFinalizeReq, user=Depends(require_user)):
    ...
    # sort chunks so conversation order is deterministic
    chunks: List[dict] = meta.get("chunks", [])
    chunks_sorted = sorted(
        chunks,
        key=lambda c: (c.get("created_at") or "", c.get("filename") or "")
    )

    print(f"[TTS FINALIZE] START session={session_id} chunks={len(chunks_sorted)} -> {out_path}")
    ...
    combined = None
    for idx, c in enumerate(chunks_sorted):
        cp = Path(c["disk_path"])
        ...

# ---------- 2C) Inspect a session (optional) ----------
@router.get("/tts-session/{session_id}", tags=["tts"])
def tts_session_info(session_id: str, user=Depends(require_user)):
    meta = _load_session(session_id.strip())
    meta["media_dir"] = str(MEDIA_DIR)
    return meta
