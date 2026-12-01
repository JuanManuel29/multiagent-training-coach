"""Shared two-phase pattern for tool-using specialist nodes: a LangChain
tool-use loop against a garmin-mcp tool subset, then one structured-output
call (raw Anthropic SDK) producing a typed SpecialistReport. See
nodes/recovery.py for the original, standalone version this was factored out
of once the same shape repeated across Load/Physio/Race Readiness.
"""
from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from coach_agent.llm import parse_structured_checked
from coach_agent.mcp_client import get_tools, parse_tool_result
from coach_agent.rag.retrieve import retrieve
from coach_agent.state import SpecialistReport

MAX_TOOL_ROUNDS = 4
RAG_K_PER_TOPIC = 3

# SpecialistReport is a shared structured-output schema across all 5 specialists,
# so Anthropic's structured-output parsing will happily invent a plausible value
# for ANY of these numeric fields even on a specialist that never touches that
# data (observed: Recovery's report came back with a non-null `acwr`, a Load-only
# field, apparently inferred from unrelated training-readiness context). These
# fields must only ever hold values a node assigned from real tool data, so every
# call through gather_and_report resets all of them to None immediately after
# parsing, before the caller assigns the one or two it actually owns.
_NUMERIC_FIELD_NAMES = (
    "acwr",
    "acute_load",
    "chronic_load",
    "hrv_last_night",
    "hrv_baseline_low",
    "hrv_baseline_high",
    "pace_drift_pct",
    "hr_drift_pct",
)


def clear_invented_numeric_fields(report: SpecialistReport) -> None:
    """Reset every real-data numeric field to None. Call on any SpecialistReport
    straight after parse_structured_checked, even for a specialist that owns none
    of these fields (e.g. nutrition.py) -- see the module-level note above."""
    for name in _NUMERIC_FIELD_NAMES:
        setattr(report, name, None)

# Shared coach-voice instruction, interpolated into every specialist's and
# synthesis's REPORT_PROMPT instead of each file duplicating its own version.
# Full rationale and before/after examples live in WRITING_GUIDE.md -- keep
# this condensed version in sync with it by hand if the guide changes.
COACH_VOICE_GUIDE = (
    "Write for a coach who is knowledgeable but not a physiologist. Spell out technical terms on "
    "first use, then you may use the short form. Never output a raw system value or code (e.g. an "
    "ALL_CAPS status label) -- always say what it means in plain words.\n\n"
    "Write like a real, experienced coach talking to their athlete: warm, direct, calm, confident, "
    "plain language. Lead with the decision, then the reason. Be specific and concrete ('easy "
    "effort, and cut it short if the first 20 minutes feel heavy') rather than vague ('a "
    "conservative approach is recommended'). Avoid filler and AI-sounding phrases such as 'it's "
    "important to note', 'leverage', 'optimal', or 'in order to'. If you're uncertain, say so "
    "plainly ('I'm not fully sure yet, so watch tomorrow') rather than hedging with qualifiers.\n\n"
    "Strict punctuation rules: no semicolons. No em dashes or en dashes used as a dash -- use a "
    "period, a comma, a colon, or parentheses instead. Write ranges as '1 to 2 hours', never "
    "'1-2 hours' or '1–2 hours'. Prefer short sentences over long chained ones."
)


async def gather_evidence(query_text: str, rag_topics: list[str]) -> str:
    """Deterministic vector-search step (no LLM call) against the RAG corpus. Query
    text should come from what was actually observed this run, not a canned string,
    so retrieval is grounded in today's real numbers. Returns "" if nothing was
    retrieved (empty corpus, no rag_topics, or the store hasn't been built yet) so
    callers can safely skip the evidence block rather than branch on retrieval
    success -- see retrieve()'s own graceful-degradation note for why that's safe.
    """
    principles: list[str] = []
    for topic in rag_topics:
        principles.extend(await retrieve(query_text, topic=topic, k=RAG_K_PER_TOPIC))
    if not principles:
        return ""
    bullets = "\n".join(f"- {p}" for p in principles)
    return (
        "\n\nRelevant training-science context (for your reasoning only -- cite the "
        "idea in your own words if it's genuinely relevant to today's numbers, don't "
        "quote it verbatim, and ignore anything here that doesn't actually apply):\n"
        f"{bullets}"
    )


async def gather_and_report(
    *,
    tool_names: set[str],
    chat_model: BaseChatModel,
    gather_system_prompt: str,
    report_system_prompt: str,
    user_content: str,
    report_model: str,
    rag_topics: list[str] | None = None,
) -> tuple[SpecialistReport, dict[str, Any]]:
    """Returns the structured report plus a `raw` dict of this run's tool results,
    decoded via parse_tool_result and keyed by tool name (last call wins if a tool
    was called more than once). `raw` lets a node attach real numeric fields onto
    its SpecialistReport programmatically after the LLM call, without asking the
    LLM to transcribe numbers it already received as text -- see recovery.py/
    load.py/physio.py for how each node picks the fields it needs from it.
    """
    tools = await get_tools(tool_names)
    tools_by_name = {t.name: t for t in tools}
    chat = chat_model.bind_tools(tools) if tools else chat_model

    messages: list[SystemMessage | HumanMessage | AIMessage | ToolMessage] = [
        SystemMessage(content=gather_system_prompt),
        HumanMessage(content=user_content),
    ]

    gathered: list[str] = []
    raw: dict[str, Any] = {}
    for _ in range(MAX_TOOL_ROUNDS):
        ai_msg = await chat.ainvoke(messages)
        messages.append(ai_msg)
        if not ai_msg.tool_calls:
            break
        for call in ai_msg.tool_calls:
            tool = tools_by_name[call["name"]]
            result = await tool.ainvoke(call["args"])
            gathered.append(f"{call['name']}({call['args']}) -> {result}")
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
            try:
                raw[call["name"]] = parse_tool_result(result)
            except Exception:
                pass  # a tool result that doesn't decode cleanly just isn't available for raw fields

    transcript = "\n\n".join(gathered) or "(no tool calls were made)"

    evidence_block = ""
    if rag_topics:
        evidence_block = await gather_evidence(transcript, rag_topics)

    report = parse_structured_checked(
        model=report_model,
        max_tokens=2048,
        system=report_system_prompt,
        messages=[
            {
                "role": "user",
                "content": f"{user_content}\n\nTool results:\n{transcript}{evidence_block}",
            }
        ],
        output_format=SpecialistReport,
    )
    clear_invented_numeric_fields(report)
    return report, raw


def format_report_context(label: str, report: SpecialistReport) -> str:
    """Compact summary of another specialist's report, for nodes (Nutrition, Race
    Readiness) that consume prior reports as input context. Deliberately terse --
    just enough for the consuming specialist to reason from, not enough to invite
    copy-pasting it back out as if it were a new finding.
    """
    flags = "; ".join(report.flags) if report.flags else "none"
    return (
        f"{label}: {report.headline} "
        f"(action: {report.action or 'none'}; flags: {flags})"
    )
