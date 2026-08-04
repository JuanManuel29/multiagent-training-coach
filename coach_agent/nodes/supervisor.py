"""Supervisor: grounds temporal context and decides which specialists to dispatch.

Today's date always comes from the wall clock, never the LLM -- with one narrow
exception: the eval harness (eval/run_backtest.py) sets COACH_ASSISTANT_EVAL_DATE to
simulate running the system on a past date, since Garmin's history-by-date tools
(get_hrv_data(date), get_training_readiness(date), etc.) return genuine historical
values for any date, making real retrospective backtesting possible against real data
rather than mocked fixtures. Production runs never set this env var. Note:
get_upcoming_events (garmin_mcp/tools/planned.py) still computes days_until from the
*real* current date internally, not this override, so backtesting a race-adjacent
past date can show anachronistic race-proximity info -- a known, documented eval
harness limitation rather than something worth engineering around for one flag.

cycle_position is a short judgment call (Sonnet) over the upcoming-race horizon; a
real per-query intent parser (e.g. "just checking in" vs "race readiness question")
is a later refinement -- for now dispatch is a fixed policy: always run
Recovery/Load/Physio/Nutrition, and Race Readiness only when a race is within
RACE_READINESS_HORIZON_DAYS.
"""
from __future__ import annotations

import os
from datetime import date

from coach_agent.llm import JUDGMENT_MODEL, get_anthropic_client
from coach_agent.mcp_client import get_tools, parse_tool_result
from coach_agent.state import RaceEvent, TemporalContext

RACE_READINESS_HORIZON_DAYS = 112  # ~16 weeks

CYCLE_POSITION_PROMPT = (
    "You are the Supervisor of a coach's assistant for an endurance athlete. Based on the "
    "upcoming race (if any) and days until it, write ONE short phrase (under 12 words) "
    "describing where the athlete is in their training cycle -- e.g. 'mid-block, no upcoming "
    "race', '4 weeks out, build phase', 'race week, tapering'. Respond with just the phrase."
)


async def ground_context() -> TemporalContext:
    today = os.environ.get("COACH_ASSISTANT_EVAL_DATE") or date.today().isoformat()

    events_tools = await get_tools({"get_upcoming_events"})
    raw_events = await events_tools[0].ainvoke({"horizon_days": 180})
    parsed = parse_tool_result(raw_events)
    events = [parsed] if isinstance(parsed, dict) else parsed

    next_race = None
    days_to_next_race = None
    if events:
        soonest = min(events, key=lambda e: e["days_until"])
        next_race = RaceEvent(**soonest)
        days_to_next_race = soonest["days_until"]

    anthro = get_anthropic_client()
    cycle_msg = anthro.messages.create(
        model=JUDGMENT_MODEL,
        max_tokens=64,
        system=CYCLE_POSITION_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Today: {today}. Next race: {next_race.model_dump() if next_race else 'none'}."
                ),
            }
        ],
    )
    cycle_position = "".join(b.text for b in cycle_msg.content if b.type == "text").strip()

    return TemporalContext(
        today=today,
        cycle_position=cycle_position or None,
        next_race=next_race,
        days_to_next_race=days_to_next_race,
    )


def should_run_race_readiness(temporal_context: TemporalContext) -> bool:
    return (
        temporal_context.days_to_next_race is not None
        and 0 <= temporal_context.days_to_next_race <= RACE_READINESS_HORIZON_DAYS
    )
