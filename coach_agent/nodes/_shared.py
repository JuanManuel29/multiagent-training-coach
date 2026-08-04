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
from coach_agent.state import SpecialistReport

MAX_TOOL_ROUNDS = 4


async def gather_and_report(
    *,
    tool_names: set[str],
    chat_model: BaseChatModel,
    gather_system_prompt: str,
    report_system_prompt: str,
    user_content: str,
    report_model: str,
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

    return parse_structured(
        model=report_model,
        max_tokens=2048,
        system=report_system_prompt,
        messages=[{"role": "user", "content": f"{user_content}\n\nTool results:\n{transcript}"}],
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
