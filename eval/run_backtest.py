"""Retrospective backtesting: runs the real graph against real historical Garmin
data for each case in backtest_cases.yaml, using COACH_ASSISTANT_EVAL_DATE
(see coach_agent/nodes/supervisor.py) to simulate running the system on that
date. No mocked/frozen fixtures -- Garmin's date-scoped tools (get_hrv_data(date),
get_training_readiness(date), etc.) return genuine historical values, so backtesting
against the real garmin-mcp server is both simpler and more faithful than building a
fake data layer (see docs/architecture.md Milestone 7 findings).

Uses the real checkpointer since the graph can interrupt() at human_review, but
never resumes it -- for backtesting we only need the Briefing synthesis produced,
not the full approval workflow.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from coach_agent.checkpointer import checkpointer_cm  # noqa: E402
from coach_agent.graph import build_graph  # noqa: E402
from coach_agent.state import Briefing  # noqa: E402
from eval.metrics import JudgeVerdict, judge_case  # noqa: E402

CASES_PATH = Path(__file__).parent / "backtest_cases.yaml"
RESULTS_PATH = Path(__file__).parent.parent / "docs" / "eval-results.md"


async def run_case(case: dict) -> Briefing | None:
    os.environ["COACH_ASSISTANT_EVAL_DATE"] = case["query_date"]
    try:
        async with checkpointer_cm() as checkpointer:
            graph = build_graph(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": f"eval-{case['id']}"}}
            result = await graph.ainvoke({"thread_id": f"eval-{case['id']}"}, config)
            return result.get("briefing")
    finally:
        os.environ.pop("COACH_ASSISTANT_EVAL_DATE", None)


def _fmt_verdict(v: JudgeVerdict) -> str:
    checks = (
        f"signal={'y' if v.identified_key_signal else 'n'}, "
        f"direction={'y' if v.directionally_right else 'n'}, "
        f"no-false-alarm/no-miss={'y' if v.avoided_false_alarms_or_missed_flags else 'n'}"
    )
    return f"**{v.verdict.upper()}** ({checks})\n\n{v.rationale}"


def write_results_md(rows: list[tuple[dict, Briefing | None, JudgeVerdict]]) -> None:
    lines = [
        "# Evaluation Results",
        "",
        "Retrospective backtesting against real historical Garmin data. See "
        "`eval/backtest_cases.yaml` for the hand-labeled cases and "
        "`eval/run_backtest.py` / `eval/metrics.py` for the harness.",
        "",
        f"**Cases run: {len(rows)}**",
        "",
    ]
    for case, briefing, verdict in rows:
        lines.append(f"## {case['id']} ({case['query_date']})")
        lines.append("")
        lines.append(f"**Scenario:** {case['description'].strip()}")
        lines.append("")
        lines.append(f"**Known outcome (hand-labeled):** {case['known_outcome'].strip()}")
        lines.append("")
        if briefing:
            lines.append(f"**System summary:** {briefing.summary}")
            lines.append("")
            lines.append(f"**System recommendation:** {briefing.recommendation}")
            lines.append("")
            lines.append(
                f"**Coach note drafted:** {'yes -- ' + briefing.coach_note_draft if briefing.coach_note_draft else 'no'}"
            )
        else:
            lines.append("**System summary:** (no briefing produced -- run failed)")
        lines.append("")
        lines.append(f"**Judge verdict:** {_fmt_verdict(verdict)}")
        lines.append("")
        lines.append("---")
        lines.append("")

    RESULTS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {RESULTS_PATH}")


async def main() -> None:
    cases = yaml.safe_load(CASES_PATH.read_text(encoding="utf-8"))["cases"]
    rows = []
    for case in cases:
        print(f"Running case {case['id']!r} (query_date={case['query_date']})...")
        briefing = await run_case(case)
        print("  synthesis complete, judging...")
        verdict = judge_case(case, briefing)
        print(f"  verdict: {verdict.verdict}")
        rows.append((case, briefing, verdict))
    write_results_md(rows)


if __name__ == "__main__":
    asyncio.run(main())
