"""Mechanical enforcement of WRITING_GUIDE.md's punctuation rules, layered on top
of (not instead of) the COACH_VOICE_GUIDE prompt instruction in nodes/_shared.py --
prompts are a strong steer, not a guarantee, so this is the backstop.
"""
from __future__ import annotations

import re

from pydantic import BaseModel

BANNED_CHARS = {
    ";": "semicolon",
    "—": "em dash",
    "–": "en dash",
}

_EM_DASH_RE = re.compile(r"\s*—\s*")
_EN_DASH_RE = re.compile(r"\s*–\s*")
_SEMICOLON_RE = re.compile(r";\s*")


def find_banned_punctuation(text: str) -> list[str]:
    """Which banned characters (by name, deduplicated, in first-seen order) appear in text."""
    found: list[str] = []
    for char, name in BANNED_CHARS.items():
        if char in text and name not in found:
            found.append(name)
    return found


def validate_copy(model: BaseModel) -> dict[str, list[str]]:
    """Field name -> banned punctuation names found in it, for every str/list[str]
    field on the model. Safe to run indiscriminately over every field (including
    non-prose Literal fields like `specialist`/`confidence`) since those values
    never contain these characters anyway. Empty dict means clean.
    """
    violations: dict[str, list[str]] = {}
    for field_name, value in model:
        if isinstance(value, str):
            found = find_banned_punctuation(value)
        elif isinstance(value, list) and value and isinstance(value[0], str):
            found = sorted({name for item in value for name in find_banned_punctuation(item)})
        else:
            continue
        if found:
            violations[field_name] = found
    return violations


_SENTENCE_START_RE = re.compile(r"(^\s*|[.!?]\s+)([a-z])")
# Abbreviations whose period never actually ends a sentence -- without this,
# "a snack (e.g. fruit + yogurt)" becomes "(e.g. Fruit + yogurt)", which is
# exactly as wrong as the bug this capitalization pass was added to fix.
_SENTENCE_ABBREVIATION_RE = re.compile(r"\b(e\.g|i\.e|etc|vs|approx|mr|mrs|ms|dr)$", re.IGNORECASE)


def _capitalize_sentence_starts(text: str) -> str:
    """Uppercases the first letter at the start of the string and right after
    any sentence-ending [.!?] -- substituting a semicolon for a period (below)
    creates a new sentence boundary whose next word was never meant to be
    capitalized (e.g. "...reserve. it's a recovery blip")."""

    def _replace(m: re.Match) -> str:
        before_period = text[: m.start()]
        if _SENTENCE_ABBREVIATION_RE.search(before_period):
            return m.group(0)
        return m.group(1) + m.group(2).upper()

    return _SENTENCE_START_RE.sub(_replace, text)


def _scrub_text(text: str) -> str:
    text = _SEMICOLON_RE.sub(". ", text)
    text = _EM_DASH_RE.sub(", ", text)
    text = _EN_DASH_RE.sub("-", text)
    text = text.strip()
    return _capitalize_sentence_starts(text)


def scrub_banned_punctuation(model: BaseModel) -> BaseModel:
    """Deterministic last-resort fix, applied only after a retry has already failed.
    Simple, not clever: semicolons and em dashes become sentence/clause breaks,
    en dashes become hyphens (handles the common "a dash used as a hyphen between
    numbers" case; a genuine range like "1 to 2 hours" should already be phrased
    that way per the prompt, not rely on this scrub to fix it).
    """
    updates: dict[str, object] = {}
    for field_name, value in model:
        if isinstance(value, str) and find_banned_punctuation(value):
            updates[field_name] = _scrub_text(value)
        elif isinstance(value, list) and value and isinstance(value[0], str):
            if any(find_banned_punctuation(item) for item in value):
                updates[field_name] = [_scrub_text(item) for item in value]
    if not updates:
        return model
    return model.model_copy(update=updates)
