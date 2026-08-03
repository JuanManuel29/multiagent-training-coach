"""Completed-activity tools: 'what did I actually do'."""
from __future__ import annotations

from garminconnect import Garmin

from garmin_mcp.schemas import ActivityDetail, ActivitySplit, CompletedActivity


def _to_completed_activity(raw: dict) -> CompletedActivity:
    start_local = raw.get("startTimeLocal") or ""
    return CompletedActivity(
        activity_id=raw["activityId"],
        date=start_local.split(" ")[0] if start_local else start_local,
        name=raw.get("activityName", ""),
        sport=(raw.get("activityType") or {}).get("typeKey"),
        duration_secs=raw.get("duration"),
        distance_meters=raw.get("distance"),
        avg_hr=raw.get("averageHR"),
        max_hr=raw.get("maxHR"),
        calories=raw.get("calories"),
        elevation_gain=raw.get("elevationGain"),
        training_load=raw.get("activityTrainingLoad"),
        aerobic_training_effect=raw.get("aerobicTrainingEffect"),
        anaerobic_training_effect=raw.get("anaerobicTrainingEffect"),
        avg_power=raw.get("avgPower"),
        normalized_power=raw.get("normPower"),
    )


def get_completed_activities(
    client: Garmin, start_date: str, end_date: str, activity_type: str | None = None
) -> list[CompletedActivity]:
    """Completed activities between start_date and end_date (inclusive), normalized."""
    raw = client.get_activities_by_date(start_date, end_date, activity_type)
    return [_to_completed_activity(a) for a in raw]


def get_activity_details(client: Garmin, activity_id: str) -> ActivityDetail:
    """Per-lap splits for an activity, plus computed pace/HR drift across the session.

    Uses lap-level splits (get_activity_splits) rather than the full metric-by-metric
    detail payload (get_activity_details), which is enormous (~1MB) and not needed for
    drift analysis.
    """
    raw = client.get_activity_splits(activity_id)
    laps = raw.get("lapDTOs", [])
    splits = [
        ActivitySplit(
            lap_index=lap.get("lapIndex", i + 1),
            distance_meters=lap.get("distance"),
            duration_secs=lap.get("duration"),
            avg_speed_mps=lap.get("averageSpeed"),
            avg_hr=lap.get("averageHR"),
            avg_power=lap.get("averagePower"),
            avg_cadence=lap.get("averageRunCadence"),
            ground_contact_time_ms=lap.get("groundContactTime"),
            elevation_gain=lap.get("elevationGain"),
        )
        for i, lap in enumerate(laps)
    ]

    pace_drift_pct = None
    hr_drift_pct = None
    if len(splits) >= 2:
        first, last = splits[0], splits[-1]
        if first.avg_speed_mps and last.avg_speed_mps:
            pace_drift_pct = (last.avg_speed_mps - first.avg_speed_mps) / first.avg_speed_mps * 100
        if first.avg_hr and last.avg_hr:
            hr_drift_pct = (last.avg_hr - first.avg_hr) / first.avg_hr * 100

    return ActivityDetail(
        activity_id=int(activity_id),
        splits=splits,
        pace_drift_pct=pace_drift_pct,
        hr_drift_pct=hr_drift_pct,
    )
