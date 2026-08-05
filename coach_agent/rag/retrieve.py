"""Deterministic vector-search retrieval against the sqlite-vec RAG store built by
ingest.py. Not an LLM call -- a plain KNN lookup -- so it adds no extra model latency
or cost to a specialist's gather_and_report() run. retrieve() never raises: a missing
store, a Voyage API error (including rate limits -- wave 1's three specialists fire
their embedding calls concurrently, and a free-tier Voyage account with no payment
method on file is capped at 3 requests/minute, so this is an expected occasional
occurrence, not just a defensive edge case), or any other embedding failure all
degrade to an empty result so a specialist run continues without evidence grounding
rather than crashing.
"""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import sqlite_vec
import voyageai
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent.parent / "data" / "rag.sqlite"
EMBED_MODEL = "voyage-4-lite"

_client: voyageai.AsyncClient | None = None


def _get_client() -> voyageai.AsyncClient:
    global _client
    if _client is None:
        _client = voyageai.AsyncClient()
    return _client


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    return conn


async def retrieve(query_text: str, topic: str, k: int = 3, db_path: Path = DB_PATH) -> list[str]:
    """Return up to k retrieved principle texts for `topic`, most relevant first.

    `query_text` should be built from what a specialist actually observed (its own
    gathered tool-result summary), not a generic canned query, so retrieval is
    grounded in today's real numbers rather than a fixed lookup.
    """
    if not db_path.exists():
        return []

    client = _get_client()
    try:
        result = await client.embed([query_text], model=EMBED_MODEL, input_type="query")
    except Exception:
        logger.warning("RAG retrieval embedding call failed for topic=%r; skipping evidence", topic)
        return []
    query_embedding = result.embeddings[0]

    conn = _connect(db_path)
    try:
        rows = conn.execute(
            "SELECT content FROM principles "
            "WHERE embedding MATCH ? AND topic = ? AND k = ? "
            "ORDER BY distance",
            (sqlite_vec.serialize_float32(query_embedding), topic, k),
        ).fetchall()
    finally:
        conn.close()
    return [row[0] for row in rows]
