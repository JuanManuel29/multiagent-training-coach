"""Model-tier helpers.

claude-sonnet-5 for judgment-heavy reasoning (Supervisor routing, Synthesis,
Race Readiness); claude-haiku-4-5 for the more mechanical specialists
(Recovery, Load, Physio), which mostly do structured extraction over
already-normalized garmin-mcp tool output.
"""
from __future__ import annotations

from functools import lru_cache

import anthropic
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

load_dotenv()

SPECIALIST_MODEL = "claude-haiku-4-5"
JUDGMENT_MODEL = "claude-sonnet-5"


@lru_cache
def get_specialist_chat_model() -> ChatAnthropic:
    """For the tool-use half of a mechanical specialist node (Recovery/Load/Physio)."""
    return ChatAnthropic(model=SPECIALIST_MODEL, max_tokens=1024)


@lru_cache
def get_judgment_chat_model() -> ChatAnthropic:
    """For the tool-use half of a judgment-heavy node (Race Readiness) or Supervisor routing."""
    return ChatAnthropic(model=JUDGMENT_MODEL, max_tokens=2048)


@lru_cache
def get_anthropic_client() -> anthropic.Anthropic:
    """Raw SDK client, used for the structured-output half of every node
    (client.messages.parse(..., output_format=SomePydanticModel))."""
    return anthropic.Anthropic()
