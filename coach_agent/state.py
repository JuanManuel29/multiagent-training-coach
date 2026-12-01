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
    action_label: str | None = None
    """A 3 to 6 word imperative label for `action` (e.g. "Keep efforts easy"),
    for the verdict header's summary chips -- never a truncation of `action`,
    a genuine short paraphrase. None whenever `action` is None."""
    flags: list[str]
    raw_data_refs: dict = {}

    # Real numeric data already fetched from Garmin, captured programmatically
    # (never LLM-written) so dashboard visuals can show genuine values instead
    # of re-deriving or inventing them. None when the underlying tool wasn't
    # called or didn't return the field this run -- callers must treat None as
    # "no visual for this metric," never as zero.
    acwr: float | None = None
    acute_load: float | None = None
    chronic_load: float | None = None
    hrv_last_night: int | None = None
    hrv_baseline_low: int | None = None
    hrv_baseline_high: int | None = None
    pace_drift_pct: float | None = None
    hr_drift_pct: float | None = None


class Briefing(BaseModel):
    summary: str
    specialist_reports: list[SpecialistReport]
    recommendation: str
    coach_note_draft: str | None = None
    verdict: str | None = None
    """Short imperative headline (under ~6 words, e.g. "Train easy today") for the
    verdict-first dashboard header. None only if synthesis somehow omits it --
    the frontend falls back to the top specialist's own headline in that case."""


class CoachAssistantState(BaseModel):
    thread_id: str = "default"
    temporal_context: TemporalContext | None = None
    dispatch_list: list[str] = []
    specialist_reports: Annotated[list[SpecialistReport], _reset_or_append] = []
    briefing: Briefing | None = None
    human_decision: Literal["approved", "edited", "rejected"] | None = None
    final_note: str | None = None
    revision_feedback: str | None = None
