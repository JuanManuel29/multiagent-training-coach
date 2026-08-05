"""Shared two-phase pattern for tool-using specialist nodes: a LangChain
tool-use loop against a garmin-mcp tool subset, then one structured-output
call (raw Anthropic SDK) producing a typed SpecialistReport. See
nodes/recovery.py for the original, standalone version this was factored out
of once the same shape repeated across Load/Physio/Race Readiness.
"""
from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from coach_agent.llm import parse_structured
from coach_agent.mcp_client import get_tools
from coach_agent.rag.retrieve import retrieve
from coach_agent.state import SpecialistReport

MAX_TOOL_ROUNDS = 4
RAG_K_PER_TOPIC = 3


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
) -> SpecialistReport:
    tools = await get_tools(tool_names)
    tools_by_name = {t.name: t for t in tools}
    chat = chat_model.bind_tools(tools) if tools else chat_model

    messages: list[SystemMessage | HumanMessage | AIMessage | ToolMessage] = [
        SystemMessage(content=gather_system_prompt),
        HumanMessage(content=user_content),
    ]

    gathered: list[str] = []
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

    transcript = "\n\n".join(gathered) or "(no tool calls were made)"

    evidence_block = ""
    if rag_topics:
        evidence_block = await gather_evidence(transcript, rag_topics)

    return parse_structured(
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
