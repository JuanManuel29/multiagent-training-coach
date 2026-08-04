"""Nutrition specialist: heuristic-only, no data feed of its own (see README scope notes --
this is general sports-nutrition guidance scaled to training demand, not personalized dietary
advice). Runs sequentially after the parallel wave since it reasons over the other specialists'
reports rather than calling any garmin-mcp tool directly.
"""
from __future__ import annotations

from coach_agent.llm import SPECIALIST_MODEL, parse_structured
from coach_agent.nodes._shared import format_report_context
from coach_agent.state import SpecialistReport, TemporalContext

REPORT_PROMPT = (
    "You are the Nutrition specialist -- a sports-nutrition expert. You have no data feed of your "
    "own: you reason only from the Recovery and Load context below, scaling general heuristics "
    "(carbohydrate intake, hydration, timing) to current training demand and recovery state. This "
    "is general heuristic guidance, not personalized dietary advice -- do not invent specifics "
    "(exact grams, brand recommendations) you cannot support from the context given.\n\n"
    "The Recovery/Load context is for YOUR reasoning only -- do not restate their findings as your "
    "own. Only bring in a shared data point if you're adding NEW nutrition-specific interpretation "
    "(e.g. what a recovery deficit implies for glycogen/protein timing) that they didn't already say.\n\n"
    "Produce a SpecialistReport with specialist='nutrition'.\n"
    "`headline`: your single most useful nutrition takeaway, stated as a recommendation.\n"
    "`findings`: at most 2 bullets, nutrition-specific reasoning only. If nothing notable applies "
    "today, leave this empty rather than restating recovery/load data.\n"
    "`action`: one concrete, specific nutrition or hydration action for today or this week.\n"
    "`flags`: at most 1, only if something is genuinely notable nutritionally. Usually empty."
)


async def run_nutrition(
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
    return parse_structured(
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
