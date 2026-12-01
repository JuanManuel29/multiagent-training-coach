"""API-facing request/response shapes. Reuses coach_agent.state's Pydantic
models directly for the graph's own domain objects (Briefing, SpecialistReport)
rather than redefining them, so the backend can never drift from the schema
the graph actually produces.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from coach_agent.state import Briefing

BriefingStatus = Literal["empty", "pending_review", "complete"]


class BriefingStateResponse(BaseModel):
    thread_id: str
    date: str
    status: BriefingStatus
    briefing: Briefing | None = None
    final_note: str | None = None
    human_decision: Literal["approved", "edited", "rejected"] | None = None


class ResumeRequest(BaseModel):
    action: Literal["approved", "edited", "rejected"]
    edited_text: str | None = None
    feedback: str | None = None
