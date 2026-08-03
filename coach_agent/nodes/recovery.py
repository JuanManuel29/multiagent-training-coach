"""Recovery specialist: HRV, sleep, resting HR, Garmin's own training-readiness score."""
from __future__ import annotations

from coach_agent.llm import SPECIALIST_MODEL, get_specialist_chat_model
from coach_agent.nodes._shared import gather_and_report
from coach_agent.state import SpecialistReport, TemporalContext

TOOLS = {"get_hrv_status", "get_sleep_summary", "get_resting_hr", "get_training_readiness"}

GATHER_PROMPT = (
    "You are the Recovery specialist on a coach's assistant team for an endurance athlete. "
    "Given today's date, call the available tools to gather the athlete's HRV, sleep, resting "
    "heart rate, and Garmin's own training-readiness score for today. Stop calling tools once "
    "you have enough to assess recovery status -- you do not need every tool if some already "
    "give you a clear picture."
)

REPORT_PROMPT = (
    "You are the Recovery specialist. Based on the tool results gathered below, produce a "
    "SpecialistReport with specialist='recovery'. Cite the actual numbers in `findings`. Only "
    "add to `flags` things a coach would actually want to know about -- an unremarkable day "
    "should have an empty flags list, not a padded one."
)


async def run_recovery(temporal_context: TemporalContext) -> SpecialistReport:
    return await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_specialist_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=f"Today is {temporal_context.today}. Assess the athlete's current recovery status.",
        report_model=SPECIALIST_MODEL,
    )
