"""Milestone 2 verification: spawn garmin_mcp.server as a real MCP subprocess
over stdio, list its tools, and call every one of them against the real
Garmin account -- the same transport coach_agent will use via
langchain-mcp-adapters, so this is a faithful end-to-end check.
"""
from __future__ import annotations

import asyncio
import json
import sys
from datetime import date, timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

today = date.today()
week_ago = today - timedelta(days=7)


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "garmin_mcp.server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print(f"Discovered {len(tools.tools)} tools:")
            for t in tools.tools:
                print(f"  - {t.name}: {t.description[:80]!r}")

            calls = [
                ("get_planned_sessions", {"start_date": week_ago.isoformat(), "end_date": (today + timedelta(days=14)).isoformat()}),
                ("get_upcoming_events", {"horizon_days": 120}),
                ("get_completed_activities", {"start_date": week_ago.isoformat(), "end_date": today.isoformat()}),
                ("get_hrv_status", {"date": today.isoformat()}),
                ("get_sleep_summary", {"date": today.isoformat()}),
                ("get_resting_hr", {"date": today.isoformat()}),
                ("get_training_readiness", {"date": today.isoformat()}),
                ("get_training_load_status", {"date": today.isoformat()}),
                ("get_body_battery", {"start_date": week_ago.isoformat(), "end_date": today.isoformat()}),
                ("get_race_predictions", {}),
            ]

            results = {}
            for name, args in calls:
                res = await session.call_tool(name, args)
                if res.is_error:
                    text = " ".join(c.text for c in res.content if hasattr(c, "text"))
                    print(f"\n=== {name} [ERROR] ===\n{text}")
                    results[name] = None
                    continue
                payload = [c.text for c in res.content if hasattr(c, "text")]
                parsed = [json.loads(p) for p in payload]
                results[name] = parsed[0] if len(parsed) == 1 else parsed
                status = "ok"
                print(f"\n=== {name} [{status}] ===")
                print(json.dumps(results[name], indent=2)[:600])

            # get_activity_details needs a real activity id -- pull one from completed activities
            completed = results.get("get_completed_activities")
            if isinstance(completed, dict):
                completed = [completed]
            if completed:
                activity_id = str(completed[0]["activity_id"])
                res = await session.call_tool("get_activity_details", {"activity_id": activity_id})
                if res.is_error:
                    text = " ".join(c.text for c in res.content if hasattr(c, "text"))
                    print(f"\n=== get_activity_details [ERROR] ===\n{text}")
                else:
                    payload = [c.text for c in res.content if hasattr(c, "text")]
                    parsed = json.loads(payload[0])
                    print("\n=== get_activity_details [ok] ===")
                    print(json.dumps(parsed, indent=2)[:600])
            else:
                print("\nNo completed activities in range -- skipped get_activity_details")


if __name__ == "__main__":
    asyncio.run(main())
