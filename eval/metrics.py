"""Rubric-based LLM-as-judge for backtest cases.

Deliberately qualitative rather than an invented numeric score: rates whether the
briefing identified the key signal, was directionally right, and avoided both false
alarms and missed flags, against the case's hand-labeled known_outcome.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from coach_agent.llm import JUDGMENT_MODEL, parse_structured
from coach_agent.state import Briefing

JUDGE_PROMPT = (
    "You are grading a training-readiness AI system's output against a hand-labeled "
    "known outcome from the athlete's real training history -- what a coach looking "
    "back on this period would say actually mattered. Rate:\n"
    "- identified_key_signal: did the briefing correctly identify the key signal "
    "described in the known outcome (even if using different words)?\n"
    "- directionally_right: was its recommendation directionally right given that signal?\n"
    "- avoided_false_alarms_or_missed_flags: did it avoid both flagging non-issues and "
    "staying quiet when it shouldn't have?\n"
    "Give an overall verdict (pass/partial/fail) with a short rationale citing "
    "specifics from the briefing, not just restating the known outcome."
)


class JudgeVerdict(BaseModel):
    identified_key_signal: bool
    directionally_right: bool
    avoided_false_alarms_or_missed_flags: bool
    verdict: Literal["pass", "partial", "fail"]
    rationale: str


def judge_case(case: dict, briefing: Briefing | None) -> JudgeVerdict:
    if briefing is None:
        return JudgeVerdict(
            identified_key_signal=False,
            directionally_right=False,
            avoided_false_alarms_or_missed_flags=False,
            verdict="fail",
            rationale="No briefing was produced (the run failed before reaching synthesis).",
        )

    briefing_text = (
        f"Summary: {briefing.summary}\n"
        f"Recommendation: {briefing.recommendation}\n"
        f"Coach note draft: {briefing.coach_note_draft or '(none -- no note was warranted)'}\n\n"
        "Specialist reports:\n"
        + "\n".join(
            f"[{r.specialist}] {r.headline} -- findings: {r.findings}; "
            f"action: {r.action or 'none'}; flags: {r.flags}"
            for r in briefing.specialist_reports
        )
    )

    return parse_structured(
        model=JUDGMENT_MODEL,
        max_tokens=1024,
        output_config={"effort": "medium"},
        system=JUDGE_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Known outcome (hand-labeled by the athlete):\n{case['known_outcome']}\n\n"
                    f"System's briefing:\n{briefing_text}"
                ),
            }
        ],
        output_format=JudgeVerdict,
    )
