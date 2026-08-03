"""garmin-mcp: exposes Garmin Connect (planned sessions, completed activities,
physiology) as normalized MCP tools for the coach-assistant agents.

One Garmin account is the source of truth for all three domains here, since
TrainingPeaks syncs planned sessions into Garmin Connect rather than
exposing a personal API of its own (see docs/architecture.md).
"""
from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()

from mcp.server.mcpserver import MCPServer  # noqa: E402

from garmin_mcp.auth import get_client  # noqa: E402
from garmin_mcp.tools import completed as completed_tools
from garmin_mcp.tools import physiology as physiology_tools
from garmin_mcp.tools import planned as planned_tools

mcp = MCPServer(
    "garmin-mcp",
    instructions=(
        "Tools for reasoning about a runner/triathlete's training: what was "
        "prescribed (planned sessions, races), what was actually executed "
        "(completed activities), and current physiological state (HRV, "
        "sleep, resting HR, training readiness, training load). All dates "
        "are ISO 'YYYY-MM-DD' strings."
    ),
)


@mcp.tool()
def get_planned_sessions(start_date: str, end_date: str) -> list[dict]:
    """Prescribed training sessions between start_date and end_date (inclusive).

    Call this to see what the coach's plan calls for in a date range -- sport,
    target duration/distance, and structured target-zone steps where available.
    """
    client = get_client()
    sessions = planned_tools.get_planned_sessions(client, start_date, end_date)
    return [s.model_dump() for s in sessions]


@mcp.tool()
def get_upcoming_events(horizon_days: int = 120) -> list[dict]:
    """Upcoming races within horizon_days, with priority (A/B/C) where known.

    Merges Garmin's best-effort synced calendar with the athlete's manually
    maintained race list (config/races.yaml), which is authoritative for
    priority. Check `priority_source` on each event: 'manual_override' is
    trustworthy, 'garmin_synced' or 'unknown' should be treated with caution.
    """
    client = get_client()
    events = planned_tools.get_upcoming_events(client, horizon_days)
    return [e.model_dump() for e in events]


@mcp.tool()
def get_completed_activities(
    start_date: str, end_date: str, activity_type: str | None = None
) -> list[dict]:
    """Actually-executed activities between start_date and end_date (inclusive).

    activity_type filters to one of: cycling, running, swimming, multi_sport,
    fitness_equipment, hiking, walking, other. Omit to get all types.
    """
    client = get_client()
    activities = completed_tools.get_completed_activities(client, start_date, end_date, activity_type)
    return [a.model_dump() for a in activities]


@mcp.tool()
def get_activity_details(activity_id: str) -> dict:
    """Per-lap splits for one completed activity, with computed pace/HR drift
    across the session -- use this to spot fatigue-driven form breakdown
    within a single session (e.g. was the athlete slowing down / HR creeping
    up over the course of a long run).
    """
    client = get_client()
    return completed_tools.get_activity_details(client, activity_id).model_dump()


@mcp.tool()
def get_hrv_status(date: str) -> dict:
    """HRV for a given date: last-night reading, 7-day baseline, and status
    (e.g. balanced/unbalanced/low).
    """
    client = get_client()
    return physiology_tools.get_hrv_status(client, date).model_dump()


@mcp.tool()
def get_sleep_summary(date: str) -> dict:
    """Sleep summary for a given date: total sleep, stage breakdown, sleep score feedback."""
    client = get_client()
    return physiology_tools.get_sleep_summary(client, date).model_dump()


@mcp.tool()
def get_resting_hr(date: str) -> dict:
    """Resting heart rate for a given date."""
    client = get_client()
    return physiology_tools.get_resting_hr(client, date).model_dump()


@mcp.tool()
def get_training_readiness(date: str) -> dict:
    """Garmin's own 0-100 training-readiness score for a given date, plus the
    contributing factors (sleep, recovery time, HRV, acute load, stress
    history). Call this first when asked how ready the athlete is today.
    """
    client = get_client()
    return physiology_tools.get_training_readiness(client, date).model_dump()


@mcp.tool()
def get_training_load_status(date: str) -> dict:
    """Garmin's own training-status/load assessment for a given date: acute
    vs chronic load, acute:chronic workload ratio and status, VO2max, and a
    load-balance feedback label (e.g. aerobic-low shortage).
    """
    client = get_client()
    return physiology_tools.get_training_load_status(client, date).model_dump()


@mcp.tool()
def get_body_battery(start_date: str, end_date: str) -> list[dict]:
    """Daily Body Battery charge/drain between start_date and end_date (inclusive)."""
    client = get_client()
    points = physiology_tools.get_body_battery(client, start_date, end_date)
    return [p.model_dump() for p in points]


@mcp.tool()
def get_race_predictions() -> dict:
    """Garmin's current predicted race times (5K, 10K, half marathon, marathon),
    as supplementary context for race-readiness reasoning.
    """
    client = get_client()
    return physiology_tools.get_race_predictions(client).model_dump()


if __name__ == "__main__":
    mcp.run()
