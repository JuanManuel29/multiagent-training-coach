"""Milestone 4 verification: run the full supervisor + parallel-dispatch graph
against real data and confirm all specialist reports land, with wall-clock
timing as a sanity check that wave 1 actually ran in parallel (not summed).
"""
from __future__ import annotations

import asyncio
import sys
import time

from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from coach_agent.graph import build_graph  # noqa: E402


async def main() -> None:
    graph = build_graph()
    start = time.monotonic()
    result = await graph.ainvoke({"thread_id": "demo"})
    elapsed = time.monotonic() - start

    print(f"Elapsed: {elapsed:.1f}s")
    print(f"Dispatch list: {result['dispatch_list']}")
    print(f"Temporal context: {result['temporal_context']}")
    print(f"\n{len(result['specialist_reports'])} specialist reports:")
    for r in result["specialist_reports"]:
        print(f"\n=== {r.specialist} [{r.confidence}] ===")
        print(f"headline: {r.headline}")
        for f in r.findings:
            print(f"  - {f}")
        if r.action:
            print(f"  action: {r.action}")
        if r.flags:
            print(f"  FLAGS: {r.flags}")


if __name__ == "__main__":
    asyncio.run(main())
