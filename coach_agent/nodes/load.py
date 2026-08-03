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
    "You are the Load specialist. Based on the tool results gathered below, produce a "
    "SpecialistReport with specialist='load'. Cover: plan compliance (were sessions completed, "
    "modified, or missed), and the acute:chronic load/overreach picture. Cite actual numbers "
    "in `findings`. Only add to `flags` things a coach would actually want to know about."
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
