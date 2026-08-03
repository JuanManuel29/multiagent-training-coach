"""Physio/biomechanics specialist: within-session pace/HR drift, fatigue-driven form breakdown."""
from __future__ import annotations

from datetime import date, timedelta

from coach_agent.llm import SPECIALIST_MODEL, get_specialist_chat_model
from coach_agent.nodes._shared import gather_and_report
from coach_agent.state import SpecialistReport, TemporalContext

TOOLS = {"get_completed_activities", "get_activity_details"}

GATHER_PROMPT = (
    "You are the Physio/Biomechanics specialist on a coach's assistant team for an endurance "
    "athlete. Given today's date, find the athlete's most recent completed activity (or the "
    "most notable one -- longest or hardest -- in the last several days) and pull its per-lap "
    "split details. Look for pace/HR drift across the session (slowing down or cardiac drift "
    "over time) as a signal of fatigue-driven form breakdown. If there's no recent activity, "
    "say so rather than calling tools unnecessarily."
)

REPORT_PROMPT = (
    "You are the Physio/Biomechanics specialist. Based on the tool results gathered below, "
    "produce a SpecialistReport with specialist='physio'. If drift/degradation is present, "
    "cite the actual numbers (pace_drift_pct, hr_drift_pct, ground contact time trend). If "
    "nothing notable was found (e.g. no recent activity, or a clean single-lap effort with no "
    "drift signal), the headline should say so plainly -- 'nominal' is a valid, useful answer, "
    "not a failure."
)


async def run_physio(temporal_context: TemporalContext) -> SpecialistReport:
    window_start = (date.fromisoformat(temporal_context.today) - timedelta(days=7)).isoformat()
    return await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_specialist_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=(
            f"Today is {temporal_context.today}. Look for biomechanical fatigue signals in "
            f"activities completed between {window_start} and {temporal_context.today}."
        ),
        report_model=SPECIALIST_MODEL,
    )
