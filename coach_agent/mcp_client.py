"""Wires the coach_agent LangGraph app up to garmin-mcp via langchain-mcp-adapters,
so specialist nodes can bind a subset of its tools to a LangChain chat model.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

_client = MultiServerMCPClient(
    {
        "garmin": {
            "command": sys.executable,
            "args": ["-m", "garmin_mcp.server"],
            "transport": "stdio",
        }
    }
)

_tools_cache: list[BaseTool] | None = None


async def get_all_tools() -> list[BaseTool]:
    global _tools_cache
    if _tools_cache is None:
        _tools_cache = await _client.get_tools()
    return _tools_cache


async def get_tools(names: set[str]) -> list[BaseTool]:
    """The subset of garmin-mcp tools whose name is in `names`, in a stable order."""
    all_tools = await get_all_tools()
    selected = [t for t in all_tools if t.name in names]
    missing = names - {t.name for t in selected}
    if missing:
        raise ValueError(f"Unknown garmin-mcp tool name(s): {missing}")
    return selected


def parse_tool_result(result: Any) -> list[dict] | dict:
    """Decode a garmin-mcp tool's raw list-of-text-blocks return value into plain
    dict(s) -- one dict per block if the tool returned a list of items, or a single
    dict if it returned one object.
    """
    if not isinstance(result, list):
        return result
    parsed = [json.loads(block["text"]) for block in result if isinstance(block, dict) and "text" in block]
    return parsed[0] if len(parsed) == 1 else parsed
