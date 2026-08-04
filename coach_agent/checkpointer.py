"""SQLite-backed checkpointer so interrupts (human-in-the-loop) survive a process
restart, not just in-memory continuation within one run.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "checkpoints.sqlite"

# Our custom Pydantic state types get pickled into checkpoints; the default
# permissive-with-warning behavior will become a hard block in a future langgraph
# version (LANGGRAPH_STRICT_MSGPACK), so allowlist them explicitly now rather than
# waiting for that to break.
_ALLOWED_MSGPACK_MODULES = [
    ("coach_agent.state", "TemporalContext"),
    ("coach_agent.state", "RaceEvent"),
    ("coach_agent.state", "SpecialistReport"),
    ("coach_agent.state", "Briefing"),
]


@asynccontextmanager
async def checkpointer_cm():
    """Async context manager yielding an AsyncSqliteSaver backed by
    data/checkpoints.sqlite (the graph is invoked via ainvoke throughout, so the
    checkpointer must be the async variant -- the sync SqliteSaver raises
    NotImplementedError on aget_tuple/etc).
    Usage: `async with checkpointer_cm() as checkpointer: graph = build_graph(checkpointer)`.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(str(DB_PATH)) as conn:
        serde = JsonPlusSerializer(allowed_msgpack_modules=_ALLOWED_MSGPACK_MODULES)
        yield AsyncSqliteSaver(conn, serde=serde)
