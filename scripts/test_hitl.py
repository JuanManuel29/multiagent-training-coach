"""Milestone 5 verification: exercise the interrupt() / Command(resume=...) /
SqliteSaver persistence mechanics directly, without paying for a full 5-specialist
real-data run each time.

Seeds a synthetic checkpoint right after "synthesis" (via aupdate_state, as if that
node had just produced a briefing with a coach_note_draft), then continues execution
-- which hits the real conditional edge and the real human_review node, so this is a
genuine test of our production graph wiring, just skipping the expensive upstream.

Usage:
  uv run python scripts/test_hitl.py trigger   # seed + run to the interrupt, then exit
  uv run python scripts/test_hitl.py resume    # separate process: reconnect, inspect
                                                # pending state, resume with approval
  uv run python scripts/test_hitl.py reject    # separate process: reconnect, resume
                                                # with rejection (loops back to synthesis
                                                # -- will actually call the LLM once)
"""
from __future__ import annotations

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()

from langgraph.types import Command  # noqa: E402

from coach_agent.checkpointer import checkpointer_cm  # noqa: E402
from coach_agent.graph import build_graph  # noqa: E402
from coach_agent.state import Briefing, SpecialistReport, TemporalContext  # noqa: E402

THREAD_ID = "hitl-test"
CONFIG = {"configurable": {"thread_id": THREAD_ID}}

FAKE_REPORTS = [
    SpecialistReport(
        specialist="recovery",
        headline="Severely suppressed recovery, 3rd consecutive day",
        confidence="high",
        findings=["HRV 40% below 28-day baseline for 3 straight days", "Training readiness score 12 (very low)"],
        flags=["Sustained HRV suppression -- consider a down day"],
    ),
    SpecialistReport(
        specialist="load",
        headline="High compliance, ACWR creeping toward overreach territory",
        confidence="high",
        findings=["ACWR 1.45, above the typical 1.3 caution threshold"],
        flags=["ACWR trending into overreach range"],
    ),
]

FAKE_BRIEFING = Briefing(
    summary="Recovery has been suppressed for 3 days while load has been climbing -- classic early overreach signature.",
    specialist_reports=FAKE_REPORTS,
    recommendation="Consider swapping tomorrow's threshold session for an easy day.",
    coach_note_draft=(
        "Heads up -- HRV has been suppressed for 3 straight days and ACWR is climbing toward "
        "overreach territory (1.45). Might be worth easing tomorrow's threshold session."
    ),
)


async def trigger() -> None:
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        seed_state = {
            "thread_id": THREAD_ID,
            "temporal_context": TemporalContext(today="2026-08-03").model_dump(),
            "specialist_reports": [r.model_dump() for r in FAKE_REPORTS],
            "briefing": FAKE_BRIEFING.model_dump(),
        }
        await graph.aupdate_state(CONFIG, seed_state, as_node="synthesis")
        result = await graph.ainvoke(None, CONFIG)
        interrupts = result.get("__interrupt__")
        print("Interrupted:", bool(interrupts))
        if interrupts:
            print("Interrupt payload:", interrupts[0].value)
        state = await graph.aget_state(CONFIG)
        print("Pending next node(s):", state.next)


async def no_trigger() -> None:
    """Confirm the quiet path: no coach_note_draft -> straight to END, no interrupt."""
    quiet_thread = "hitl-test-quiet"
    quiet_config = {"configurable": {"thread_id": quiet_thread}}
    quiet_briefing = FAKE_BRIEFING.model_copy(update={"coach_note_draft": None})

    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        seed_state = {
            "thread_id": quiet_thread,
            "temporal_context": TemporalContext(today="2026-08-03").model_dump(),
            "specialist_reports": [r.model_dump() for r in FAKE_REPORTS],
            "briefing": quiet_briefing.model_dump(),
        }
        await graph.aupdate_state(quiet_config, seed_state, as_node="synthesis")
        result = await graph.ainvoke(None, quiet_config)
        interrupts = result.get("__interrupt__")
        print("Interrupted:", bool(interrupts))
        state = await graph.aget_state(quiet_config)
        print("Pending next node(s):", state.next)
        assert not interrupts and state.next == (), "expected the quiet path to reach END with no interrupt"
        print("Quiet path confirmed: reached END with no human-in-the-loop gate.")


async def resume(action: str) -> None:
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        state = await graph.aget_state(CONFIG)
        print("Reconnected. Pending next node(s):", state.next)
        assert state.next == ("human_review",), f"expected a pending interrupt, got {state.next}"

        if action == "approved":
            resume_value = {"action": "approved"}
        elif action == "edited":
            resume_value = {"action": "edited", "edited_text": "Edited by athlete before sending."}
        elif action == "rejected":
            resume_value = {"action": "rejected", "feedback": "Too alarmist, soften the tone."}
        else:
            raise ValueError(action)

        result = await graph.ainvoke(Command(resume=resume_value), CONFIG)
        print("human_decision:", result.get("human_decision"))
        print("final_note:", result.get("final_note"))
        briefing = result.get("briefing")
        if briefing:
            draft = briefing["coach_note_draft"] if isinstance(briefing, dict) else briefing.coach_note_draft
            print("briefing.coach_note_draft (post-resume):", draft)

        final_state = await graph.aget_state(CONFIG)
        print("Final pending next node(s):", final_state.next)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "trigger"
    if mode == "trigger":
        asyncio.run(trigger())
    elif mode == "no-trigger":
        asyncio.run(no_trigger())
    elif mode in ("resume", "approved"):
        asyncio.run(resume("approved"))
    elif mode == "edited":
        asyncio.run(resume("edited"))
    elif mode == "reject":
        asyncio.run(resume("rejected"))
    else:
        raise SystemExit(f"unknown mode {mode!r}")
