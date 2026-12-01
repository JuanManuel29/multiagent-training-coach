"""Scan frontend/app and frontend/components for WRITING_GUIDE.md's banned
punctuation (semicolons, em dashes, en dashes) in UI copy.

This is a lightweight line-based scanner, not a TSX parser: it skips `//` comment
lines and semicolons that are plain JS/TS statement terminators (a semicolon at
end-of-line, or followed only by whitespace/a line comment, is almost always
syntax, not prose), then flags anything left. It will have some false positives
(e.g. a semicolon inside a `style={{ ... }}` CSS string) -- treat its output as a
review list, not a hard gate. Run with: uv run python scripts/scan_banned_punctuation.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = [REPO_ROOT / "frontend" / "app", REPO_ROOT / "frontend" / "components"]

BANNED = {
    "—": "em dash",
    "–": "en dash",
}
# Semicolons are checked separately -- most are legitimate JS/TS statement
# terminators, so only an *interior* semicolon (not followed solely by
# whitespace/`//...`/end-of-line) is worth flagging. HTML entities like
# `&apos;`/`&amp;`/`&rarr;` are stripped first so their own terminating `;`
# never counts as prose punctuation.
HTML_ENTITY_RE = re.compile(r"&#?\w+;")
INTERIOR_SEMICOLON_RE = re.compile(r";(?!\s*(//.*)?$)")


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    """Returns (line_number, kind, line_text) for every suspected violation."""
    hits: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*"):
            continue
        for char, name in BANNED.items():
            if char in line:
                hits.append((lineno, name, line.strip()))
        line_sans_entities = HTML_ENTITY_RE.sub("", line)
        if INTERIOR_SEMICOLON_RE.search(line_sans_entities):
            hits.append((lineno, "semicolon (interior)", line.strip()))
    return hits


def main() -> int:
    any_hits = False
    for scan_dir in SCAN_DIRS:
        if not scan_dir.exists():
            continue
        for path in sorted(scan_dir.rglob("*.tsx")):
            for lineno, kind, text in scan_file(path):
                any_hits = True
                rel = path.relative_to(REPO_ROOT)
                print(f"{rel}:{lineno}: {kind}: {text}")
    if not any_hits:
        print("No banned punctuation found in frontend/app or frontend/components.")
        return 0
    print("\nReview the lines above -- some may be false positives (e.g. inline CSS strings).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
