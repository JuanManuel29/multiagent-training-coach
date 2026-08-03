"""Nutrition specialist: heuristic-only, no data feed of its own (see README scope notes --
this is general sports-nutrition guidance scaled to training demand, not personalized dietary
advice). Runs sequentially after the parallel wave since it reasons over the other specialists'
reports rather than calling any garmin-mcp tool directly.
"""
from __future__ import annotations

from coach_agent.llm import SPECIALIST_MODEL, get_anthropic_client
from coach_agent.state import SpecialistReport, TemporalContext

REPORT_PROMPT = (
    "You are the Nutrition specialist on a coach's assistant team for an endurance athlete. "
    "You have no data feed of your own -- you reason only from the Recovery and Load reports "
    "below, scaling general sports-nutrition heuristics (carbohydrate intake, hydration) to "
    "current training demand and recovery state. Produce a SpecialistReport with "
    "specialist='nutrition'. This is general heuristic guidance, not personalized dietary "
    "advice -- do not invent specifics (exact grams, brand recommendations) you cannot "
    "support from the reports given. If nothing notable applies today, say so plainly."
)


async def run_nutrition(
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
    anthro = get_anthropic_client()
    response = anthro.messages.parse(
        model=SPECIALIST_MODEL,
        max_tokens=2048,
        system=REPORT_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Today is {temporal_context.today}.\n\n{context_summary}",
            }
        ],
        output_format=SpecialistReport,
    )
    report = response.parsed_output
    if report is None:
        raise RuntimeError("Nutrition specialist failed to produce a structured report")
    return report
