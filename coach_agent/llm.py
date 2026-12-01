"""Model-tier helpers.

claude-sonnet-5 for judgment-heavy reasoning (Supervisor routing, Synthesis,
Race Readiness); claude-haiku-4-5 for the more mechanical specialists
(Recovery, Load, Physio), which mostly do structured extraction over
already-normalized garmin-mcp tool output.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

import anthropic
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langsmith import traceable
from langsmith.wrappers import wrap_anthropic

from coach_agent.copy_validation import scrub_banned_punctuation, validate_copy

logger = logging.getLogger(__name__)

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


_VOICE_RETRY_NOTE = (
    "\n\nYour previous attempt used punctuation this product forbids: {violations}. Rewrite your "
    "entire response following the rules above exactly -- no semicolons, no em dashes, no en "
    "dashes used as a dash. Use a period, a comma, a colon, or parentheses instead, and phrase any "
    "range as '1 to 2 hours' rather than with a dash."
)


def parse_structured_checked(**kwargs: Any) -> Any:
    """parse_structured, plus WRITING_GUIDE.md's punctuation rules as a mechanical
    backstop on top of the COACH_VOICE_GUIDE prompt instruction every specialist
    and synthesis already includes: validate the output, retry once with a
    corrective instruction if it's violated, and if it's still violated after the
    retry, apply a deterministic scrub rather than surface broken-looking output
    or fail the run over a punctuation mark.
    """
    output = parse_structured(**kwargs)
    violations = validate_copy(output)
    if not violations:
        return output

    all_names = sorted({name for names in violations.values() for name in names})
    retry_kwargs = dict(kwargs)
    retry_kwargs["system"] = kwargs["system"] + _VOICE_RETRY_NOTE.format(
        violations=", ".join(all_names)
    )
    output = parse_structured(**retry_kwargs)
    violations = validate_copy(output)
    if not violations:
        return output

    logger.warning(
        "parse_structured_checked: punctuation scrub fired after retry for model=%s, fields=%s",
        kwargs.get("model"),
        list(violations.keys()),
    )
    return scrub_banned_punctuation(output)
