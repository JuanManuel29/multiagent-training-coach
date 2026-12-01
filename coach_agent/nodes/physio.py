"""Physio/biomechanics specialist: within-session pace/HR drift, fatigue-driven form breakdown."""
from __future__ import annotations

from datetime import date, timedelta

from coach_agent.llm import SPECIALIST_MODEL, get_specialist_chat_model
from coach_agent.nodes._shared import COACH_VOICE_GUIDE, gather_and_report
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
    "You are the Physio/Biomechanics specialist -- an expert in fatigue-driven form breakdown and "
    "running mechanics. Based on the tool results gathered below, produce a SpecialistReport with "
    "specialist='physio'.\n\n"
    f"{COACH_VOICE_GUIDE}\n\n"
    "Spell out 'cardiac drift (heart rate creeping up at the same pace)' and 'ground contact time "
    "(how long the foot stays on the ground per stride)' on first use, then you may use the short "
    "form. Never output a raw field name (e.g. 'pace_drift_pct') -- describe what it means instead.\n\n"
    "`headline`: your single most important conclusion. If nothing notable was found (no recent "
    "activity, or a clean effort with no drift signal), say so plainly -- 'nominal' is a valid, "
    "useful answer, not a failure.\n"
    "`findings`: at most 2 bullets, each ONE short sentence (roughly 20 words). If drift/"
    "degradation is present, interpret the actual numbers -- what they suggest about fatigue or "
    "form, not just the values. If nominal, leave this empty rather than padding it.\n"
    "`action`: one concrete recommendation, one sentence, only if there's a real biomechanical "
    "signal worth acting on (e.g. a form cue, a session-intensity adjustment); leave null on a "
    "nominal day.\n"
    "`action_label`: a 3 to 6 word imperative label for `action`, a genuine short paraphrase, not "
    "a truncation. Null if `action` is null.\n"
    "`flags`: at most 1, only for a genuine fatigue-driven form concern not already stated in "
    "`headline` or `findings`. Usually empty."
)


async def run_physio(temporal_context: TemporalContext) -> SpecialistReport:
    window_start = (date.fromisoformat(temporal_context.today) - timedelta(days=7)).isoformat()
    report, raw = await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_specialist_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=(
            f"Today is {temporal_context.today}. Look for biomechanical fatigue signals in "
            f"activities completed between {window_start} and {temporal_context.today}."
        ),
        report_model=SPECIALIST_MODEL,
        rag_topics=["biomechanics_fatigue"],
    )
    details = raw.get("get_activity_details") or {}
    report.pace_drift_pct = details.get("pace_drift_pct")
    report.hr_drift_pct = details.get("hr_drift_pct")
    return report
