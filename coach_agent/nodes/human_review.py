"""Human-in-the-loop gate. Only reached when synthesis decided a coach-note draft
is warranted (see the conditional edge in graph.py) -- the system never auto-sends
anything, and this node's whole job is to pause and wait for an explicit human
decision before the note goes anywhere.

Resume payload shape (passed via `Command(resume=...)` from the caller):
  {"action": "approved"} -- use the draft as-is
  {"action": "edited", "edited_text": "..."} -- use the athlete's edited version
  {"action": "rejected", "feedback": "..."} -- discard, revise via one more synthesis pass
"""
from __future__ import annotations

from langgraph.graph import END
from langgraph.types import Command, interrupt

from coach_agent.state import CoachAssistantState


def human_review_node(state: CoachAssistantState) -> Command:
    decision = interrupt(
        {
            "coach_note_draft": state.briefing.coach_note_draft,
            "summary": state.briefing.summary,
        }
    )

    action = decision["action"]
    if action == "approved":
        return Command(
            update={"human_decision": "approved", "final_note": state.briefing.coach_note_draft},
            goto=END,
        )
    if action == "edited":
        return Command(
            update={"human_decision": "edited", "final_note": decision["edited_text"]},
            goto=END,
        )
    if action == "rejected":
        return Command(
            update={"human_decision": "rejected", "revision_feedback": decision.get("feedback")},
            goto="synthesis",
        )
    raise ValueError(f"Unknown human_review action: {action!r}")
