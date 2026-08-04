"""Load specialist: plan compliance and acute:chronic training load."""
from __future__ import annotations

from datetime import date, timedelta

from coach_agent.llm import SPECIALIST_MODEL, get_specialist_chat_model
from coach_agent.nodes._shared import gather_and_report
from coach_agent.state import SpecialistReport, TemporalContext

TOOLS = {"get_planned_sessions", "get_completed_activities", "get_training_load_status"}

GATHER_PROMPT = (
    "You are the Load specialist on a coach's assistant team for an endurance athlete. Given "
    "today's date, call the available tools to compare what was prescribed against what was "
    "actually executed over the last 7-10 days, and check Garmin's own acute:chronic training "
    "load status for today. Stop calling tools once you have enough to assess compliance and "
    "load risk."
)

REPORT_PROMPT = (
    "You are the Load specialist -- an expert in training-load management and periodization. "
    "Based on the tool results gathered below, produce a SpecialistReport with specialist='load'.\n\n"
    "`headline`: your single most important conclusion about compliance or load risk, stated as a "
    "conclusion (e.g. 'Compliance slippage, not overreach, is the real signal this week').\n"
    "`findings`: at most 3 bullets. Each is ONE sentence that interprets a number -- e.g. what a "
    "given ACWR value implies for injury/overreach risk, not just the value itself. Cover plan "
    "compliance and load risk only where there's something non-obvious to say; skip the rest.\n"
    "`action`: one concrete, specific recommendation about this week's training load or session "
    "compliance (or state plainly that current load management is fine as-is).\n"
    "`flags`: at most 2, only genuine risks (overreach, a missed key session with real "
    "consequences). Empty is normal on a well-managed week."
)


async def run_load(temporal_context: TemporalContext) -> SpecialistReport:
    window_start = (date.fromisoformat(temporal_context.today) - timedelta(days=10)).isoformat()
    return await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_specialist_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=(
            f"Today is {temporal_context.today}. Assess plan compliance and training load risk "
            f"using the window {window_start} to {temporal_context.today}."
        ),
        report_model=SPECIALIST_MODEL,
    )
