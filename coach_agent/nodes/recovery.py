"""Recovery specialist: HRV, sleep, resting HR, Garmin's own training-readiness score."""
from __future__ import annotations

from coach_agent.llm import SPECIALIST_MODEL, get_specialist_chat_model
from coach_agent.nodes._shared import COACH_VOICE_GUIDE, gather_and_report
from coach_agent.state import SpecialistReport, TemporalContext

TOOLS = {
    "get_hrv_status",
    "get_sleep_summary",
    "get_resting_hr",
    "get_training_readiness",
    "get_body_battery",
}

GATHER_PROMPT = (
    "You are the Recovery specialist on a coach's assistant team for an endurance athlete. "
    "Given today's date, call the available tools to gather the athlete's heart rate "
    "variability (HRV), sleep, resting heart rate, Garmin's own training-readiness score, and "
    "recent Body Battery (energy reserve) trend. Stop calling tools once you have enough to "
    "assess recovery status -- you do not need every tool if some already give you a clear "
    "picture. Body Battery is most useful as a multi-day trend, not a single reading -- pull a "
    "few days if you call it."
)

REPORT_PROMPT = (
    "You are the Recovery specialist -- a sports-science expert on autonomic recovery, sleep, and "
    "readiness. Based on the tool results gathered below, produce a SpecialistReport with "
    "specialist='recovery'.\n\n"
    f"{COACH_VOICE_GUIDE}\n\n"
    "Spell out 'heart rate variability (HRV)' and 'acute:chronic workload ratio (ACWR)' on first "
    "use, not the bare abbreviation, then you may use the short form.\n\n"
    "`headline`: your single most important conclusion, stated as a conclusion, not a status label "
    "(e.g. 'Recovery time, not sleep or HRV, is the limiting factor today' beats 'Readiness is 55').\n"
    "`findings`: at most 3 bullets. Each is ONE short sentence (roughly 20 words, not a compound "
    "clause chain) that interprets a number -- say what it means, not only what it is. Skip "
    "anything unremarkable; don't pad the list.\n"
    "`action`: one concrete, specific thing the athlete should do today because of this (or state "
    "plainly that no change is needed). This is the single most useful sentence in the report -- "
    "make it count, and keep it to one sentence.\n"
    "`action_label`: a 3 to 6 word imperative label for `action` (e.g. 'Keep efforts easy'), "
    "a genuine short paraphrase, not a truncation. Null if `action` is null.\n"
    "`flags`: at most 2, only things a coach would genuinely want to know about that you haven't "
    "already said in `headline` or `findings` -- a flag that repeats them is not a flag. Empty is "
    "normal and preferred on an unremarkable day; do not manufacture one to fill the field."
)


async def run_recovery(temporal_context: TemporalContext) -> SpecialistReport:
    report, raw = await gather_and_report(
        tool_names=TOOLS,
        chat_model=get_specialist_chat_model(),
        gather_system_prompt=GATHER_PROMPT,
        report_system_prompt=REPORT_PROMPT,
        user_content=f"Today is {temporal_context.today}. Assess the athlete's current recovery status.",
        report_model=SPECIALIST_MODEL,
        rag_topics=["hrv_recovery", "sleep_science"],
    )
    hrv = raw.get("get_hrv_status") or {}
    report.hrv_last_night = hrv.get("last_night_avg")
    report.hrv_baseline_low = hrv.get("baseline_low")
    report.hrv_baseline_high = hrv.get("baseline_high")
    return report
