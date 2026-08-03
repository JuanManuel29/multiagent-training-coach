"""Recovery specialist: HRV, sleep, resting HR, Garmin's own training-readiness score.

Two-phase per node: (1) a short LangChain tool-use loop against a subset of
garmin-mcp's tools to gather data, (2) one structured-output call via the raw
Anthropic SDK (client.messages.parse) to produce the typed SpecialistReport.
"""
from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from coach_agent.llm import SPECIALIST_MODEL, get_anthropic_client, get_specialist_chat_model
from coach_agent.mcp_client import get_tools
from coach_agent.state import SpecialistReport, TemporalContext

RECOVERY_TOOLS = {"get_hrv_status", "get_sleep_summary", "get_resting_hr", "get_training_readiness"}

GATHER_SYSTEM_PROMPT = (
    "You are the Recovery specialist on a coach's assistant team for an endurance athlete. "
    "Given today's date, call the available tools to gather the athlete's HRV, sleep, resting "
    "heart rate, and Garmin's own training-readiness score for today. Stop calling tools once "
    "you have enough to assess recovery status -- you do not need every tool if some already "
    "give you a clear picture."
)

REPORT_SYSTEM_PROMPT = (
    "You are the Recovery specialist. Based on the tool results gathered below, produce a "
    "SpecialistReport with specialist='recovery'. Cite the actual numbers in `findings`. Only "
    "add to `flags` things a coach would actually want to know about -- an unremarkable day "
    "should have an empty flags list, not a padded one."
)

MAX_TOOL_ROUNDS = 4


async def run_recovery(temporal_context: TemporalContext) -> SpecialistReport:
    tools = await get_tools(RECOVERY_TOOLS)
    tools_by_name = {t.name: t for t in tools}
    chat = get_specialist_chat_model().bind_tools(tools)

    messages: list[SystemMessage | HumanMessage | AIMessage | ToolMessage] = [
        SystemMessage(content=GATHER_SYSTEM_PROMPT),
        HumanMessage(
            content=f"Today is {temporal_context.today}. Assess the athlete's current recovery status."
        ),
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

    anthro = get_anthropic_client()
    response = anthro.messages.parse(
        model=SPECIALIST_MODEL,
        max_tokens=1024,
        system=REPORT_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Today is {temporal_context.today}.\n\nTool results:\n{transcript}",
            }
        ],
        output_format=SpecialistReport,
    )
    report = response.parsed_output
    if report is None:
        raise RuntimeError("Recovery specialist failed to produce a structured report")
    return report
