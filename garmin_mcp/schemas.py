"""Normalized Pydantic schemas returned by every garmin-mcp tool.

Garmin's raw API responses are large, inconsistently shaped, and full of
fields no specialist agent needs. These models are the boundary: tools
absorb the raw shape here so nothing downstream touches a raw Garmin dict.
Fields are Optional wherever Garmin itself may omit them (e.g. no HRV
reading for a day) -- callers should reason with uncertainty, not assume
completeness.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class WorkoutStep(BaseModel):
    step_type: str | None = None
    description: str | None = None
    target_type: str | None = None
    target_low: float | None = None
    target_high: float | None = None
    end_condition: str | None = None
    end_condition_value: float | None = None


class PlannedSession(BaseModel):
    date: str
    title: str
    sport: str | None = None
    is_race: bool = False
    workout_id: int | None = None
    estimated_duration_secs: float | None = None
    estimated_distance_meters: float | None = None
    steps: list[WorkoutStep] = []
    source: Literal["garmin_synced"] = "garmin_synced"


class RaceEvent(BaseModel):
    date: str
    name: str
    priority: Literal["A", "B", "C"] | None = None
    goal_time: str | None = None
    notes: str | None = None
    days_until: int
    priority_source: Literal["manual_override", "garmin_synced", "unknown"]


class CompletedActivity(BaseModel):
    activity_id: int
    date: str
    name: str
    sport: str | None = None
    duration_secs: float | None = None
    distance_meters: float | None = None
    avg_hr: float | None = None
    max_hr: float | None = None
    calories: float | None = None
    elevation_gain: float | None = None
    training_load: float | None = None
    aerobic_training_effect: float | None = None
    anaerobic_training_effect: float | None = None
    avg_power: float | None = None
    normalized_power: float | None = None


class ActivitySplit(BaseModel):
    lap_index: int
    distance_meters: float | None = None
    duration_secs: float | None = None
    avg_speed_mps: float | None = None
    avg_hr: float | None = None
    avg_power: float | None = None
    avg_cadence: float | None = None
    ground_contact_time_ms: float | None = None
    elevation_gain: float | None = None


class ActivityDetail(BaseModel):
    activity_id: int
    splits: list[ActivitySplit]
    pace_drift_pct: float | None = None
    """Change in avg speed from first to last split; negative = slowed down."""
    hr_drift_pct: float | None = None
    """Change in avg HR from first to last split; positive = cardiac drift."""


class HrvSnapshot(BaseModel):
    date: str
    last_night_avg: int | None = None
    weekly_avg: int | None = None
    status: str | None = None
    baseline_low: int | None = None
    baseline_high: int | None = None


class SleepSnapshot(BaseModel):
    date: str
    total_sleep_secs: int | None = None
    deep_sleep_secs: int | None = None
    light_sleep_secs: int | None = None
    rem_sleep_secs: int | None = None
    awake_secs: int | None = None
    sleep_score_feedback: str | None = None
    avg_overnight_hrv: float | None = None
    resting_hr: float | None = None


class RhrSnapshot(BaseModel):
    date: str
    resting_hr: float | None = None


class ReadinessSnapshot(BaseModel):
    date: str
    score: int | None = None
    level: str | None = None
    feedback: str | None = None
    sleep_score_factor_pct: int | None = None
    recovery_time_factor_pct: int | None = None
    acwr_readiness_factor_pct: int | None = None
    """How favorable the acute:chronic ratio is as a *contributor to readiness* (higher = better).
    NOT the ACWR ratio itself -- see LoadStatusSnapshot.acwr for the actual ratio value. Distinct
    field names on purpose: both are Garmin outputs literally named around 'ACWR' but are different
    quantities, which has caused reasoning agents to treat them as conflicting readings of the same
    number."""
    hrv_factor_pct: int | None = None
    stress_history_factor_pct: int | None = None
    recovery_time_minutes: float | None = None


class LoadStatusSnapshot(BaseModel):
    date: str
    training_status_feedback: str | None = None
    vo2max: float | None = None
    acute_load: float | None = None
    chronic_load: float | None = None
    acwr: float | None = None
    acwr_status: str | None = None
    load_balance_feedback: str | None = None


class BodyBatteryPoint(BaseModel):
    date: str
    charged: float | None = None
    drained: float | None = None


class RacePredictions(BaseModel):
    date: str
    time_5k_secs: float | None = None
    time_10k_secs: float | None = None
    time_half_marathon_secs: float | None = None
    time_marathon_secs: float | None = None
