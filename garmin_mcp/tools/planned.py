"""Planned/prescribed tools: 'what was I supposed to do'.

Backed by Garmin's calendar-service (client.get_scheduled_workouts), which is
what actually surfaces TrainingPeaks-synced structured sessions (confirmed
empirically in Milestone 2 -- see docs/architecture.md). Race priority
(A/B/C) is NOT reliably present on synced calendar items, so
get_upcoming_events always merges in config/races.yaml, which wins on
conflicts.
"""
from __future__ import annotations

from datetime import date as Date
from datetime import datetime
from pathlib import Path

import yaml
from garminconnect import Garmin

from garmin_mcp.schemas import PlannedSession, RaceEvent, WorkoutStep

RACES_YAML = Path(__file__).resolve().parent.parent.parent / "config" / "races.yaml"


def _iter_months(start_date: str, end_date: str) -> list[tuple[int, int]]:
    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    end = datetime.strptime(end_date, "%Y-%m-%d").date()
    months = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1
    return months


def _flatten_steps(steps: list[dict]) -> list[WorkoutStep]:
    flat: list[WorkoutStep] = []
    for step in steps:
        nested = step.get("workoutSteps")
        if nested:
            flat.extend(_flatten_steps(nested))
            continue
        target_type = (step.get("targetType") or {}).get("workoutTargetTypeKey")
        flat.append(
            WorkoutStep(
                step_type=(step.get("stepType") or {}).get("stepTypeKey"),
                description=step.get("description"),
                target_type=target_type,
                target_low=step.get("targetValueOne"),
                target_high=step.get("targetValueTwo"),
                end_condition=(step.get("endCondition") or {}).get("conditionTypeKey"),
                end_condition_value=step.get("endConditionValue"),
            )
        )
    return flat


def _workout_steps(client: Garmin, workout_id: int) -> list[WorkoutStep]:
    detail = client.get_workout_by_id(workout_id)
    steps: list[WorkoutStep] = []
    for segment in detail.get("workoutSegments", []):
        steps.extend(_flatten_steps(segment.get("workoutSteps", [])))
    return steps


def get_planned_sessions(client: Garmin, start_date: str, end_date: str) -> list[PlannedSession]:
    """Prescribed sessions between start_date and end_date (inclusive), with target-zone
    structure resolved per session. One extra API call per session in range (workout
    detail lookup) -- fine for week/month-scale ranges, not for querying whole seasons.
    """
    sessions: list[PlannedSession] = []
    for year, month in _iter_months(start_date, end_date):
        calendar = client.get_scheduled_workouts(year, month)
        for item in calendar.get("calendarItems", []):
            if item.get("itemType") != "workout":
                continue
            item_date = item.get("date")
            if not (start_date <= item_date <= end_date):
                continue
            workout_id = item.get("workoutId")
            steps = _workout_steps(client, workout_id) if workout_id else []
            sessions.append(
                PlannedSession(
                    date=item_date,
                    title=item.get("title") or "",
                    sport=item.get("sportTypeKey"),
                    is_race=bool(item.get("isRace")),
                    workout_id=workout_id,
                    estimated_duration_secs=item.get("duration"),
                    estimated_distance_meters=item.get("distance"),
                    steps=steps,
                )
            )
    sessions.sort(key=lambda s: s.date)
    return sessions


def _load_manual_races() -> list[dict]:
    if not RACES_YAML.exists():
        return []
    with open(RACES_YAML, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("races", [])


def get_upcoming_events(client: Garmin, horizon_days: int = 120) -> list[RaceEvent]:
    """Upcoming races within horizon_days, merging Garmin's best-effort calendar
    signal (items with isRace set) with config/races.yaml, which is authoritative
    for priority and wins on date conflicts.
    """
    today = Date.today()
    end = today.fromordinal(today.toordinal() + horizon_days)

    garmin_races: dict[str, RaceEvent] = {}
    for year, month in _iter_months(today.isoformat(), end.isoformat()):
        calendar = client.get_scheduled_workouts(year, month)
        for item in calendar.get("calendarItems", []):
            if not item.get("isRace"):
                continue
            item_date = item.get("date")
            days_until = (datetime.strptime(item_date, "%Y-%m-%d").date() - today).days
            garmin_races[item_date] = RaceEvent(
                date=item_date,
                name=item.get("title") or "Race",
                priority=None,
                goal_time=None,
                notes=None,
                days_until=days_until,
                priority_source="garmin_synced",
            )

    manual_races: dict[str, RaceEvent] = {}
    for r in _load_manual_races():
        item_date = str(r["date"])
        days_until = (datetime.strptime(item_date, "%Y-%m-%d").date() - today).days
        if days_until < 0 or days_until > horizon_days:
            continue
        manual_races[item_date] = RaceEvent(
            date=item_date,
            name=r["name"],
            priority=r.get("priority"),
            goal_time=r.get("goal_time"),
            notes=r.get("notes"),
            days_until=days_until,
            priority_source="manual_override",
        )

    merged = {**garmin_races, **manual_races}
    return sorted(merged.values(), key=lambda e: e.date)
