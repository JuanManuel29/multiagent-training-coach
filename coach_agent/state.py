"""Shared state/report schemas for the coach_agent graph.

Only TemporalContext and SpecialistReport exist as of Milestone 3 (a single
standalone specialist node). CoachAssistantState and Briefing are added in
Milestone 4 once the full graph (supervisor + parallel dispatch + synthesis)
is built.
"""
from __future__ import annotations

from typing import Literal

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
