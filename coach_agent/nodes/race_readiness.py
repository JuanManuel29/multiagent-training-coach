"""Race Readiness specialist: taper appropriateness and whether recent load/recovery
supports the upcoming race's priority level. Judgment-heavy (Sonnet), and -- unlike
Recovery/Load/Physio -- consumes their reports as input context rather than only its
own tool calls, per the original design intent (see docs/architecture.md).
"""
from __future__ import annotations

from coach_agent.llm import JUDGMENT_MODEL, get_judgment_chat_model
from coach_agent.nodes._shared import gather_and_report
from coach_agent.state import SpecialistReport, TemporalContext

TOOLS = {"get_upcoming_events", "get_planned_sessions", "get_completed_activities", "get_race_predictions"}

GATHER_PROMPT = (
    "You are the Race Readiness specialist on a coach's assistant team for an endurance "
    "athlete. Given today's date, call the available tools to find the next upcoming race "
    "(priority, days until), the taper/planned sessions leading up to it, recent completed "
    "activities, and Garmin's current race-time predictions. Stop calling tools once you have "
    "enough to assess readiness."
)

REPORT_PROMPT = (
    "You are the Race Readiness specialist. Based on the tool results and the Recovery/Load "
    "specialist reports below, produce a SpecialistReport with specialist='race_readiness'. "
    "Reason about whether current recovery and load support the race's priority level (A races "
    "warrant more caution than C races), and whether the taper looks appropriate given days "
    "remaining. Cite actual numbers in `findings`. If no race is within a reasonable horizon, "
    "say so plainly rather than speculating."
)


async def run_race_readiness(
    temporal_context: TemporalContext,
    recovery_report: SpecialistReport,
    load_report: SpecialistReport,
) -> SpecialistReport:
    context_summary = (
        f"Recovery report: headline={recovery_report.headline!r}, "
        f"findings={recovery_report.findings}, flags={recovery_report.flags}\n"
        f"Load report: headline={load_report.headline!r}, "
        f"findings={load_report.findings}, flags={load_report.flags}"
    )
    return await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_judgment_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=(
            f"Today is {temporal_context.today}. Assess race readiness.\n\n{context_summary}"
        ),
        report_model=JUDGMENT_MODEL,
    )
