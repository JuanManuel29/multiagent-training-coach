"""Shared state/report schemas for the coach_agent graph."""
from __future__ import annotations

import operator
from typing import Annotated, Literal

from pydantic import BaseModel


class RaceEvent(BaseModel):
    date: str
    name: str
    priority: Literal["A", "B", "C"] | None = None
    goal_time: str | None = None
    notes: str | None = None
    days_until: int
    priority_source: Literal["manual_override", "garmin_synced", "unknown"]


class TemporalContext(BaseModel):
    today: str
    cycle_position: str | None = None
    next_race: RaceEvent | None = None
    days_to_next_race: int | None = None


class SpecialistReport(BaseModel):
    specialist: Literal["recovery", "load", "physio", "nutrition", "race_readiness"]
    headline: str
    confidence: Literal["high", "medium", "low"]
    findings: list[str]
    flags: list[str]
    raw_data_refs: dict = {}


class Briefing(BaseModel):
    summary: str
    specialist_reports: list[SpecialistReport]
    recommendation: str
    coach_note_draft: str | None = None


class CoachAssistantState(BaseModel):
    thread_id: str = "default"
    temporal_context: TemporalContext | None = None
    dispatch_list: list[str] = []
    specialist_reports: Annotated[list[SpecialistReport], operator.add] = []
    briefing: Briefing | None = None
    human_decision: Literal["approved", "edited", "rejected"] | None = None
    final_note: str | None = None
    revision_feedback: str | None = None
