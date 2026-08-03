"""Milestone 3 verification: run the Recovery specialist standalone against
real data and print the resulting SpecialistReport.
"""
from __future__ import annotations

import asyncio
from datetime import date

from dotenv import load_dotenv

load_dotenv()

from coach_agent.nodes.recovery import run_recovery  # noqa: E402
from coach_agent.state import TemporalContext  # noqa: E402


async def main() -> None:
    ctx = TemporalContext(today=date.today().isoformat())
    report = await run_recovery(ctx)
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
