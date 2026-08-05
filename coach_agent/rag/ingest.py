"""One-time (rerun-on-change) script that embeds the RAG corpus and writes it to a
local sqlite-vec store. Run with `uv run python -m coach_agent.rag.ingest` any time
corpus/**/*.md changes -- it fully rebuilds the store rather than diffing, since the
corpus is small enough (dozens, not thousands, of files) that a full rebuild is
cheap and simpler than incremental sync logic.

Embeds in small batches with a delay between calls rather than one big batch --
a Voyage account with no payment method on file is capped at 3 requests/minute and
10K tokens/minute, and this corpus's ~28 short documents can exceed 10K tokens in a
single call. The delay is harmless overhead on a higher-tier account and only
matters for this one-time script, not the runtime retrieval path.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

import sqlite_vec
import voyageai
import yaml
from dotenv import load_dotenv

load_dotenv()

CORPUS_DIR = Path(__file__).parent / "corpus"
DB_PATH = Path(__file__).parent.parent.parent / "data" / "rag.sqlite"
EMBED_MODEL = "voyage-4-lite"
EMBED_DIM = 1024
BATCH_SIZE = 5
SECONDS_BETWEEN_BATCHES = 21  # keeps free-tier accounts (3 RPM) comfortably under the cap


def _load_corpus_files() -> list[dict]:
    """Parse every corpus/<topic>/*.md file: YAML frontmatter (topic, title) + body."""
    entries = []
    for path in sorted(CORPUS_DIR.glob("*/*.md")):
        raw = path.read_text(encoding="utf-8")
        _, frontmatter_text, body = raw.split("---", 2)
        frontmatter = yaml.safe_load(frontmatter_text)
        entries.append(
            {
                "topic": frontmatter["topic"],
                "title": frontmatter["title"],
                "source_file": str(path.relative_to(CORPUS_DIR)),
                "content": body.strip(),
            }
        )
    return entries


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    return conn


def ingest(db_path: Path = DB_PATH) -> int:
    entries = _load_corpus_files()
    if not entries:
        raise RuntimeError(f"No corpus files found under {CORPUS_DIR}")

    client = voyageai.Client()
    # embed(input_type="document") -- these are the documents being indexed, not queries.
    # Batched (see module docstring) to stay under free-tier rate limits.
    embeddings: list[list[float]] = []
    for i in range(0, len(entries), BATCH_SIZE):
        batch = entries[i : i + BATCH_SIZE]
        result = client.embed(
            [e["content"] for e in batch], model=EMBED_MODEL, input_type="document"
        )
        embeddings.extend(result.embeddings)
        if i + BATCH_SIZE < len(entries):
            time.sleep(SECONDS_BETWEEN_BATCHES)

    conn = _connect(db_path)
    conn.execute("DROP TABLE IF EXISTS principles")
    conn.execute(
        f"CREATE VIRTUAL TABLE principles USING vec0("
        f"embedding float[{EMBED_DIM}], "
        f"topic text partition key, "
        f"+title text, "
        f"+source_file text, "
        f"+content text)"
    )
    for rowid, (entry, embedding) in enumerate(zip(entries, embeddings), start=1):
        conn.execute(
            "INSERT INTO principles(rowid, embedding, topic, title, source_file, content) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                rowid,
                sqlite_vec.serialize_float32(embedding),
                entry["topic"],
                entry["title"],
                entry["source_file"],
                entry["content"],
            ),
        )
    conn.commit()
    conn.close()
    return len(entries)


if __name__ == "__main__":
    count = ingest()
    print(f"Ingested {count} corpus entries into {DB_PATH}")
