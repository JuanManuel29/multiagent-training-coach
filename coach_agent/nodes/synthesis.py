"""Synthesis: combines all specialist reports into one explanatory briefing.

The point is the reasoning chain, not just a verdict -- the prompt explicitly
asks for *why*, citing which specialist findings drove the recommendation.
Also decides whether a coach-note draft is warranted; most days it isn't,
since only something a coach would actually want to act on should trigger
the human-in-the-loop gate downstream.
"""
from __future__ import annotations

from pydantic import BaseModel

from coach_agent.llm import JUDGMENT_MODEL, get_anthropic_client
from coach_agent.state import Briefing, SpecialistReport, TemporalContext


class _SynthesisOutput(BaseModel):
    """What the LLM actually produces -- specialist_reports is stitched in afterward
    from state rather than asked of the model, so it isn't re-typing five reports
    it already has verbatim access to.
    """

    summary: str
    recommendation: str
    coach_note_draft: str | None = None


REPORT_PROMPT = (
    "You are the Supervisor of a coach's assistant for an endurance athlete, synthesizing "
    "today's specialist reports into one coherent briefing. Produce a summary/recommendation/"
    "coach_note_draft.\n\n"
    "`summary`: 2-4 sentences giving the overall picture.\n"
    "`recommendation`: a concrete, actionable suggestion for today/this week -- explain the "
    "reasoning chain (e.g. 'Recovery is flagged because X, and Load shows Y, so this is likely "
    "Z rather than overreach; suggest...'), not just a verdict.\n"
    "`coach_note_draft`: ONLY populate this if something genuinely crosses a threshold a human "
    "coach would want to know about and act on (e.g. sustained suppressed recovery colliding "
    "with a hard prescribed session, a taper that hasn't started close to an A-priority race, "
    "clear overreach risk). On an unremarkable day, leave this null -- do not manufacture a "
    "note just to have one. If populated, keep it short (2-4 sentences) and specific, written "
    "as something the athlete could forward to their coach as-is."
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

    anthro = get_anthropic_client()
    response = anthro.messages.parse(
        model=JUDGMENT_MODEL,
        max_tokens=2048,
        output_config={"effort": "high"},
        system=REPORT_PROMPT,
        messages=[{"role": "user", "content": user_content}],
        output_format=_SynthesisOutput,
    )
    output = response.parsed_output
    if output is None:
        raise RuntimeError("Synthesis failed to produce a structured briefing")
    return Briefing(
        summary=output.summary,
        specialist_reports=specialist_reports,
        recommendation=output.recommendation,
        coach_note_draft=output.coach_note_draft,
    )
