"""Opt-in regression tests against the real Garmin account.

Skipped by default (no CI Garmin account); run locally with GARMIN_EMAIL /
GARMIN_PASSWORD set (e.g. via `uv run --env-file .env pytest garmin_mcp`) to
catch breakage from garminconnect/Garmin API changes.
"""
from __future__ import annotations

import os
from datetime import date, timedelta

import pytest

pytestmark = pytest.mark.skipif(
    not os.getenv("GARMIN_EMAIL"), reason="requires a real Garmin account (GARMIN_EMAIL/GARMIN_PASSWORD)"
)


@pytest.fixture(scope="module")
def client():
    from garmin_mcp.auth import get_client

    return get_client()


def test_training_readiness(client):
    from garmin_mcp.tools.physiology import get_training_readiness

    snapshot = get_training_readiness(client, date.today().isoformat())
    assert snapshot.date == date.today().isoformat()


def test_planned_sessions_shape(client):
    from garmin_mcp.tools.planned import get_planned_sessions

    start = (date.today() - timedelta(days=7)).isoformat()
    end = (date.today() + timedelta(days=14)).isoformat()
    sessions = get_planned_sessions(client, start, end)
    for s in sessions:
        assert start <= s.date <= end
        assert s.source == "garmin_synced"


def test_upcoming_events_manual_override_wins(client):
    from garmin_mcp.tools.planned import get_upcoming_events

    events = get_upcoming_events(client, horizon_days=180)
    manual = [e for e in events if e.priority_source == "manual_override"]
    for e in manual:
        assert e.priority in ("A", "B", "C", None)


def test_completed_activities_shape(client):
    from garmin_mcp.tools.completed import get_completed_activities

    start = (date.today() - timedelta(days=14)).isoformat()
    end = date.today().isoformat()
    activities = get_completed_activities(client, start, end)
    for a in activities:
        assert start <= a.date <= end
