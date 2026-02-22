from __future__ import annotations

import hashlib
import os
from datetime import datetime
from typing import Literal, Optional

import requests
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_NAME = "quick-pic-journal-api"
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()

# These are placeholders; you can swap later.
HF_VISION_MODEL = os.getenv("HF_VISION_MODEL", "google/paligemma2-3b-pt-224")
HF_LLM_MODEL = os.getenv("HF_LLM_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")

app = FastAPI(title=APP_NAME)

# For local dev (Vite) + Codespaces previews.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    mood: list[
        Literal["easy", "tedious", "excited", "happy", "exhausting", "peaceful"]
    ] = Field(default_factory=list)
    note: str = ""
    lat: Optional[float] = None
    lon: Optional[float] = None
    timestamp_iso: Optional[str] = None  # from EXIF or device time
    tags: list[str] = Field(default_factory=list)
    elevation_m: Optional[float] = None
    weather: Optional[str] = None


class GenerateResponse(BaseModel):
    entry: str
    title: str
    tags: list[str]
    created_at_iso: str


@app.get("/health")
def health():
    return {"ok": True, "service": APP_NAME}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hf_headers() -> dict:
    headers = {"Accept": "application/json"}
    if HF_TOKEN:
        headers["Authorization"] = f"Bearer {HF_TOKEN}"
    return headers


def _try_hf_vision_tags(image_bytes: bytes) -> list[str]:
    """
    MVP: best-effort. If HF is unavailable or unauthorized, return a fallback.
    NOTE: HF "free" experience is not guaranteed; plan for failure.
    """
    # Many HF vision endpoints differ by model task setup.
    # To keep MVP stable, we treat this as optional and return fallbacks if it fails.
    # Later we can implement model-specific payloads.
    try:
        # Generic inference endpoint
        url = f"https://api-inference.huggingface.co/models/{HF_VISION_MODEL}"
        r = requests.post(url, headers=_hf_headers(), data=image_bytes, timeout=30)
        if r.status_code != 200:
            return []
        data = r.json()

        # We do a very forgiving parse because model outputs vary.
        tags: list[str] = []
        if isinstance(data, list):
            # Often list of dicts with "label"
            for item in data[:8]:
                if isinstance(item, dict):
                    label = item.get("label") or item.get("generated_text")
                    if isinstance(label, str) and label.strip():
                        tags.append(label.strip())
        elif isinstance(data, dict):
            # Sometimes dict with "generated_text" or "text"
            txt = data.get("generated_text") or data.get("text")
            if isinstance(txt, str):
                # super naive split: you’ll improve later
                tags.extend([t.strip() for t in txt.replace("\n", ",").split(",") if t.strip()])

        # De-dup
        uniq = []
        seen = set()
        for t in tags:
            k = t.lower()
            if k not in seen:
                uniq.append(t)
                seen.add(k)

        return uniq[:8]
    except Exception:
        return []


def _generate_local(req: GenerateRequest) -> GenerateResponse:
    # A deterministic, offline-friendly fallback generator.
    mood_phrase = ", ".join(req.mood) if req.mood else "some kind of mood"
    place = "somewhere interesting"
    if req.lat is not None and req.lon is not None:
        place = f"({req.lat:.5f}, {req.lon:.5f})"
    when = req.timestamp_iso or "sometime recently"
    tags = req.tags[:]
    if req.elevation_m is not None:
        tags.append(f"{int(req.elevation_m)}m")
    if req.weather:
        tags.append(req.weather)

    title = "Quick Pic Journal"
    if req.mood:
        title = req.mood[0].capitalize() + " moment"

    note = req.note.strip()
    note_line = f'You noted: "{note}". ' if note else ""

    entry = (
        f"At {when}, you captured a moment at {place}. "
        f"It felt {mood_phrase}. "
        f"{note_line}"
        f"Tags swirling around it: {', '.join(tags) if tags else 'none yet'}."
    ).strip()

    return GenerateResponse(
        entry=entry,
        title=title,
        tags=req.tags,
        created_at_iso=datetime.utcnow().isoformat() + "Z",
    )


@app.post("/v1/generate", response_model=GenerateResponse)
async def generate_entry(payload: GenerateRequest):
    # For MVP: local generator (always works).
    # Later: call HF LLM best-effort and fall back to local.
    return _generate_local(payload)


@app.post("/v1/vision-tags")
async def vision_tags(image: UploadFile = File(...)):
    img = await image.read()
    tags = _try_hf_vision_tags(img)

    # If HF returns nothing, do a lightweight fallback.
    if not tags:
        # Tiny heuristic tags. You’ll replace later.
        tags = ["photo", "moment", "outdoors?"]
    return {
        "tags": tags,
        "sha256": _sha256_bytes(img),
        "model": HF_VISION_MODEL,
        "hf_token_set": bool(HF_TOKEN),
    }


@app.post("/v1/enrich")
async def enrich(
    lat: float = Form(...),
    lon: float = Form(...),
    timestamp_iso: str = Form(""),
):
    """
    MVP: keep it simple.
    - Elevation: best-effort via OpenTopoData if you want later.
    - Weather: skip for now or add later.
    Here we return placeholders so the UI wiring is done.
    """
    return {
        "lat": lat,
        "lon": lon,
        "timestamp_iso": timestamp_iso,
        "elevation_m": None,
        "weather": None,
    }