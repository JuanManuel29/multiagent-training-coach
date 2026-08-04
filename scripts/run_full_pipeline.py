"""Milestone 5 verification: one real end-to-end run through the full graph
(real specialists -> synthesis -> conditional human-in-the-loop gate), backed
by the SQLite checkpointer. If synthesis decides a coach note is warranted,
prints the interrupt payload and exits without resuming -- run again with
`resume` to approve it in a separate process, proving the same cross-process
persistence Milestone 5's synthetic test already established, this time on a
real run.
"""
from __future__ import annotations

import asyncio
import sys
import time

from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from langgraph.types import Command  # noqa: E402

from coach_agent.checkpointer import checkpointer_cm  # noqa: E402
from coach_agent.graph import build_graph  # noqa: E402

THREAD_ID = "daily-real"
CONFIG = {"configurable": {"thread_id": THREAD_ID}}


async def run() -> None:
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        start = time.monotonic()
        result = await graph.ainvoke({"thread_id": THREAD_ID}, CONFIG)
        elapsed = time.monotonic() - start
        print(f"Elapsed: {elapsed:.1f}s")

        interrupts = result.get("__interrupt__")
        if interrupts:
            print("\nSynthesis decided a coach note IS warranted. Interrupted, awaiting approval.")
            print("Interrupt payload:", interrupts[0].value)
            print('\nRun `uv run python scripts/run_full_pipeline.py resume` to approve it.')
            return

        briefing = result["briefing"]
        print("\nNo coach note warranted -- quiet day.")
        print("Summary:", briefing.summary)
        print("Recommendation:", briefing.recommendation)


async def resume() -> None:
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        state = await graph.aget_state(CONFIG)
        if state.next != ("human_review",):
            print(f"Nothing pending (next={state.next}) -- run without 'resume' first.")
            return
        result = await graph.ainvoke(Command(resume={"action": "approved"}), CONFIG)
        print("human_decision:", result.get("human_decision"))
        print("final_note:", result.get("final_note"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "resume":
        asyncio.run(resume())
    else:
        asyncio.run(run())
