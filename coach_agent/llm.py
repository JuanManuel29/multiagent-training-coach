"""Model-tier helpers.

claude-sonnet-5 for judgment-heavy reasoning (Supervisor routing, Synthesis,
Race Readiness); claude-haiku-4-5 for the more mechanical specialists
(Recovery, Load, Physio), which mostly do structured extraction over
already-normalized garmin-mcp tool output.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

import anthropic
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langsmith import traceable
from langsmith.wrappers import wrap_anthropic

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
    """Raw SDK client. wrap_anthropic covers client.messages.create (used directly
    by nodes/supervisor.py for the cycle-position call) -- but NOT the GA
    client.messages.parse method (see parse_structured below), which every node
    uses for its structured-output half.
    """
    return wrap_anthropic(anthropic.Anthropic())


@traceable(run_type="llm", name="Anthropic.messages.parse")
def parse_structured(**kwargs: Any) -> Any:
    """Traced wrapper around client.messages.parse(..., output_format=SomePydanticModel),
    returning the parsed Pydantic instance directly (every caller only wants
    .parsed_output, and returning the raw ParsedMessage confuses traceable's output
    serialization -- it isn't a clean fit for the SDK's internal content-block union
    types).

    langsmith.wrappers.wrap_anthropic (as of langsmith 0.10.15) only instruments
    client.messages.create/.stream and client.beta.messages.parse -- not the GA
    client.messages.parse this project uses -- so those calls silently don't show up
    in LangSmith traces if left unwrapped. Traced explicitly here instead of relying
    on wrap_anthropic to catch up.
    """
    response = get_anthropic_client().messages.parse(**kwargs)
    if response.parsed_output is None:
        raise RuntimeError(f"Model failed to produce structured output for {kwargs.get('model')}")
    return response.parsed_output
