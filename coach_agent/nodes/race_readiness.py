"""Race Readiness specialist: taper appropriateness and whether recent load/recovery
supports the upcoming race's priority level. Judgment-heavy (Sonnet), and -- unlike
Recovery/Load/Physio -- consumes their reports as input context rather than only its
own tool calls, per the original design intent (see docs/architecture.md).
"""
from __future__ import annotations

from coach_agent.llm import JUDGMENT_MODEL, get_judgment_chat_model
from coach_agent.nodes._shared import COACH_VOICE_GUIDE, format_report_context, gather_and_report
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
    "You are the Race Readiness specialist -- an expert in taper design and race-day risk "
    "calibrated to race priority. Based on the tool results and the Recovery/Load context below, "
    "produce a SpecialistReport with specialist='race_readiness'.\n\n"
    f"{COACH_VOICE_GUIDE}\n\n"
    "The Recovery/Load context is for YOUR reasoning only -- do not restate their findings "
    "verbatim. Only bring in a shared data point if you're adding NEW race-specific "
    "interpretation (e.g. what it means for taper timing or race-day risk) that they didn't "
    "already cover. Your `action` must not repeat another specialist's `action` -- if the taper "
    "plan is unaffected by anything they said, leave it null.\n\n"
    "`headline`: your single most important conclusion about readiness for this specific race, "
    "stated as a conclusion.\n"
    "`findings`: at most 3 bullets, each ONE short sentence (roughly 20 words) -- your own "
    "race-specific reasoning (taper structure, whether current recovery/load supports the race's "
    "priority level -- A races warrant more caution than C races -- days remaining), not a "
    "re-list of recovery/load numbers.\n"
    "`action`: one concrete, specific recommendation about the plan between now and race day, one "
    "sentence, or null if nothing needs to change.\n"
    "`action_label`: a 3 to 6 word imperative label for `action`, a genuine short paraphrase, not "
    "a truncation. Null if `action` is null.\n"
    "`flags`: at most 2, only genuine race-readiness risks not already stated in `headline` or "
    "`findings`. If no race is within a reasonable horizon, say so plainly rather than "
    "speculating."
)


async def run_race_readiness(
    temporal_context: TemporalContext,
    recovery_report: SpecialistReport,
    load_report: SpecialistReport,
) -> SpecialistReport:
    context_summary = "\n".join(
        [
            format_report_context("Recovery", recovery_report),
            format_report_context("Load", load_report),
        ]
    )
    report, _raw = await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_judgment_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=(
            f"Today is {temporal_context.today}. Assess race readiness.\n\n{context_summary}"
        ),
        report_model=JUDGMENT_MODEL,
        rag_topics=["taper_periodization"],
    )
    return report
