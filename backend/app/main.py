"""FastAPI service wrapping the coach_agent LangGraph for the web frontend.
Replaces the Streamlit UI's direct in-process graph calls (see
legacy/streamlit_app/) with HTTP + SSE endpoints the Next.js app consumes.

Run: `uv run uvicorn backend.app.main:app --reload --port 8000` from the repo root.
"""
from __future__ import annotations

import os
from datetime import date

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from . import service
from .schemas import BriefingStateResponse, ResumeRequest

load_dotenv()

app = FastAPI(title="Coach's Assistant API")

_default_origins = "http://localhost:3000,http://127.0.0.1:3000"
_allowed_origins = [
    origin.strip()
    for origin in os.environ.get("FRONTEND_ORIGINS", _default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/briefings/{briefing_date}", response_model=BriefingStateResponse)
async def get_briefing(briefing_date: date) -> BriefingStateResponse:
    return await service.get_briefing_state(briefing_date)


@app.post("/api/briefings/{briefing_date}/run")
async def run_briefing(briefing_date: date) -> StreamingResponse:
    return StreamingResponse(service.stream_run(briefing_date), media_type="text/event-stream")


@app.post("/api/briefings/{briefing_date}/resume")
async def resume_briefing(briefing_date: date, body: ResumeRequest) -> StreamingResponse:
    resume_value: dict[str, str] = {"action": body.action}
    if body.edited_text is not None:
        resume_value["edited_text"] = body.edited_text
    if body.feedback is not None:
        resume_value["feedback"] = body.feedback
    return StreamingResponse(
        service.stream_resume(briefing_date, resume_value), media_type="text/event-stream"
    )
