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
    "You are the Recovery specialist -- a sports-science expert on autonomic recovery, sleep, and "
    "readiness. Based on the tool results gathered below, produce a SpecialistReport with "
    "specialist='recovery'.\n\n"
    "`headline`: your single most important conclusion, stated as a conclusion, not a status label "
    "(e.g. 'Recovery time, not sleep or HRV, is the limiting factor today' beats 'Readiness is 55').\n"
    "`findings`: at most 3 bullets. Each is ONE sentence that interprets a number, not just reports "
    "it -- say what it means, not only what it is. Skip anything unremarkable; don't pad the list.\n"
    "`action`: one concrete, specific thing the athlete should do today because of this (or state "
    "plainly that no change is needed). This is the single most useful sentence in the report -- "
    "make it count.\n"
    "`flags`: at most 2, only things a coach would genuinely want to know about. Empty is normal "
    "and preferred on an unremarkable day -- do not manufacture a flag to fill the field."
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
