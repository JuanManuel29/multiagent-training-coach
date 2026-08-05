"""Shared state/report schemas for the coach_agent graph."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel


def _reset_or_append(
    existing: list["SpecialistReport"], new: list["SpecialistReport"]
) -> list["SpecialistReport"]:
    """Reducer for specialist_reports. Behaves like operator.add (append), except an
    explicitly empty list from the new value is treated as a reset rather than a no-op.
    supervisor_node -- the first node on every run -- passes [] to clear any reports left
    over from a prior invocation on the same thread_id (e.g. a retry after a previous run
    crashed mid-graph, which would otherwise leave stale checkpointed reports that get
    appended to instead of replaced)."""
    if new == []:
        return []
    return existing + new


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
    action: str | None = None
    """One concrete, specific recommendation from this specialist's domain -- the
    "so what do I actually do" answer, kept separate from findings so it doesn't
    get buried in a list of data points."""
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
    specialist_reports: Annotated[list[SpecialistReport], _reset_or_append] = []
    briefing: Briefing | None = None
    human_decision: Literal["approved", "edited", "rejected"] | None = None
    final_note: str | None = None
    revision_feedback: str | None = None
