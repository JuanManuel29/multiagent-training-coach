"""Synthesis: combines all specialist reports into one explanatory briefing.

The point is the reasoning chain, not just a verdict -- the prompt explicitly
asks for *why*, citing which specialist findings drove the recommendation.

Also always produces a coach_note_draft -- previously this was only populated on
"notable" days, which was the direct source of user-reported confusion about who
the note was for and whether its absence meant "nothing to report" or something
else. The note is now always written, addressed to the coach, and readable by
both coach and athlete: either "here's what should change and why" or "nothing
needs to change, here's why" -- both are valid, complete answers. The
human-in-the-loop gate downstream is therefore a standing review step on every
run (see graph.py's _after_synthesis_router), not a conditional one.
"""
from __future__ import annotations

from pydantic import BaseModel

from coach_agent.llm import JUDGMENT_MODEL, parse_structured_checked
from coach_agent.nodes._shared import COACH_VOICE_GUIDE
from coach_agent.state import Briefing, SpecialistReport, TemporalContext


class _SynthesisOutput(BaseModel):
    """What the LLM actually produces -- specialist_reports is stitched in afterward
    from state rather than asked of the model, so it isn't re-typing five reports
    it already has verbatim access to.
    """

    verdict: str
    summary: str
    recommendation: str
    coach_note_draft: str


REPORT_PROMPT = (
    "You are the Supervisor of a coach's assistant for an endurance athlete, synthesizing "
    "today's specialist reports into one coherent briefing. The specialists already gave their "
    "own concrete actions -- your job is to weave the most important ones into ONE coherent "
    "picture and priority order, not to re-list every specialist's findings again. Produce a "
    "verdict/summary/recommendation/coach_note_draft.\n\n"
    f"{COACH_VOICE_GUIDE}\n\n"
    "`verdict`: the single most important instruction for today, as a short imperative headline -- "
    "under 6 words, no punctuation at the end (e.g. 'Train easy today', 'Hold today's plan', "
    "'Swap today's intervals for easy'). This is read first and alone, before anything else on the "
    "page -- it must stand on its own as the one-line verdict, not a teaser for the summary.\n"
    "`summary`: 2-3 sentences, the overall picture only -- what's the one thing worth knowing.\n"
    "`recommendation`: 2-4 sentences, concrete and actionable for today/this week. Reference the "
    "reasoning chain briefly (e.g. 'Recovery is flagged because X, and Load shows Y, so this is "
    "likely Z rather than overreach') but do not restate every specialist's findings -- pick the "
    "1-2 that actually matter and say what to do about them. Do not restate a specialist's own "
    "`action` verbatim; synthesize across specialists instead.\n"
    "`coach_note_draft`: ALWAYS write this -- it is the one artifact meant for the athlete's "
    "coach specifically (though the athlete reads it too before it's sent). Its job is to answer "
    "one question for the coach: does anything about the plan need to change, and why. Two valid "
    "shapes, always in 2-3 sentences:\n"
    "  - Nothing needs to change: say so plainly, with the one-line reason (e.g. 'No changes "
    "needed -- recovery and load are both in a healthy range this week.').\n"
    "  - Something should change: say what, and the minimum reasoning a coach needs to agree with "
    "it (e.g. 'Consider swapping Thursday's threshold session for an easy run -- recovery time is "
    "elevated and load is already trending high this block.').\n"
    "Never write a status update that doesn't answer the change-or-no-change question. Do not "
    "restate the full `summary` or `recommendation` -- this is shorter and coach-decision-focused, "
    "not a recap."
)


async def run_synthesis(
    temporal_context: TemporalContext,
    specialist_reports: list[SpecialistReport],
    revision_feedback: str | None = None,
) -> Briefing:
    reports_text = "\n\n".join(
        f"[{r.specialist}] ({r.confidence} confidence)\n"
        f"headline: {r.headline}\n"
        f"findings: {r.findings}\n"
        f"action: {r.action or 'none'}\n"
        f"flags: {r.flags}"
        for r in specialist_reports
    )
    user_content = (
        f"Today: {temporal_context.today}. Cycle position: "
        f"{temporal_context.cycle_position}. Next race: "
        f"{temporal_context.next_race.model_dump() if temporal_context.next_race else 'none'}.\n\n"
        f"Specialist reports:\n\n{reports_text}"
    )
    if revision_feedback:
        user_content += (
            f"\n\nThe human athlete rejected your previous coach_note_draft with this "
            f"feedback -- revise accordingly: {revision_feedback}"
        )

    output = parse_structured_checked(
        model=JUDGMENT_MODEL,
        max_tokens=2048,
        output_config={"effort": "high"},
        system=REPORT_PROMPT,
        messages=[{"role": "user", "content": user_content}],
        output_format=_SynthesisOutput,
    )
    return Briefing(
        summary=output.summary,
        specialist_reports=specialist_reports,
        recommendation=output.recommendation,
        coach_note_draft=output.coach_note_draft,
        verdict=output.verdict,
    )
