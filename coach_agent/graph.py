"""The coach_agent graph: supervisor grounding, two parallel dispatch waves,
synthesis, and a human-in-the-loop review gate.

Wave 1 (always): Recovery, Load, Physio -- independent of each other.
Wave 2 (after wave 1 joins): Nutrition (always) and Race Readiness (only if
dispatch_list includes it) -- both consume wave 1's reports as input context,
which is why they can't run in the same wave as Recovery/Load (a correction
vs. the original doc's single 5-way fan-out -- see docs/architecture.md).

After wave 2 joins, Synthesis combines everything into one Briefing, always
including a coach_note_draft (see nodes/synthesis.py -- it's a standing artifact
for the coach now, not a conditional alert). Every run therefore routes to
human_review, which calls interrupt() and pauses -- the caller resumes it via
Command(resume=...). A rejected note loops back to synthesis once with the
athlete's feedback folded in.
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from coach_agent.nodes.human_review import human_review_node
from coach_agent.nodes.load import run_load
from coach_agent.nodes.nutrition import run_nutrition
from coach_agent.nodes.physio import run_physio
from coach_agent.nodes.race_readiness import run_race_readiness
from coach_agent.nodes.recovery import run_recovery
from coach_agent.nodes.supervisor import ground_context, should_run_race_readiness
from coach_agent.nodes.synthesis import run_synthesis
from coach_agent.state import CoachAssistantState, SpecialistReport


def _find_report(reports: list[SpecialistReport], specialist: str) -> SpecialistReport:
    return next(r for r in reports if r.specialist == specialist)


async def supervisor_node(state: CoachAssistantState) -> dict:
    ctx = await ground_context()
    dispatch = ["recovery", "load", "physio", "nutrition"]
    if should_run_race_readiness(ctx):
        dispatch.append("race_readiness")
    # Explicit reset (not just operator.add's default-empty) -- see
    # state._reset_or_append -- so a retry on a reused thread_id after a prior
    # partial run doesn't append new reports to the stale ones already checkpointed.
    return {"temporal_context": ctx, "dispatch_list": dispatch, "specialist_reports": []}


async def recovery_node(state: CoachAssistantState) -> dict:
    report = await run_recovery(state.temporal_context)
    return {"specialist_reports": [report]}


async def load_node(state: CoachAssistantState) -> dict:
    report = await run_load(state.temporal_context)
    return {"specialist_reports": [report]}


async def physio_node(state: CoachAssistantState) -> dict:
    report = await run_physio(state.temporal_context)
    return {"specialist_reports": [report]}


async def nutrition_node(state: CoachAssistantState) -> dict:
    recovery_report = _find_report(state.specialist_reports, "recovery")
    load_report = _find_report(state.specialist_reports, "load")
    report = await run_nutrition(state.temporal_context, recovery_report, load_report)
    return {"specialist_reports": [report]}


async def race_readiness_node(state: CoachAssistantState) -> dict:
    recovery_report = _find_report(state.specialist_reports, "recovery")
    load_report = _find_report(state.specialist_reports, "load")
    report = await run_race_readiness(state.temporal_context, recovery_report, load_report)
    return {"specialist_reports": [report]}


async def synthesis_node(state: CoachAssistantState) -> dict:
    briefing = await run_synthesis(
        state.temporal_context, state.specialist_reports, state.revision_feedback
    )
    return {"briefing": briefing, "revision_feedback": None}


async def _join(state: CoachAssistantState) -> dict:
    return {}


def _wave1_router(state: CoachAssistantState) -> list[Send]:
    return [Send(name, state) for name in ("recovery", "load", "physio")]


def _wave2_router(state: CoachAssistantState) -> list[Send]:
    sends = [Send("nutrition", state)]
    if "race_readiness" in state.dispatch_list:
        sends.append(Send("race_readiness", state))
    return sends


def _after_synthesis_router(state: CoachAssistantState) -> str:
    # synthesis always produces a coach_note_draft now (see nodes/synthesis.py) --
    # every run gets a standing review step before the note is considered final.
    if state.briefing:
        return "human_review"
    return END


def build_graph(checkpointer=None):
    graph = StateGraph(CoachAssistantState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("recovery", recovery_node)
    graph.add_node("load", load_node)
    graph.add_node("physio", physio_node)
    graph.add_node("join1", _join)
    graph.add_node("nutrition", nutrition_node)
    graph.add_node("race_readiness", race_readiness_node)
    graph.add_node("join2", _join)
    graph.add_node("synthesis", synthesis_node)
    graph.add_node("human_review", human_review_node)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", _wave1_router, ["recovery", "load", "physio"])
    graph.add_edge("recovery", "join1")
    graph.add_edge("load", "join1")
    graph.add_edge("physio", "join1")
    graph.add_conditional_edges("join1", _wave2_router, ["nutrition", "race_readiness"])
    graph.add_edge("nutrition", "join2")
    graph.add_edge("race_readiness", "join2")
    graph.add_edge("join2", "synthesis")
    graph.add_conditional_edges("synthesis", _after_synthesis_router, {"human_review": "human_review", END: END})
    # human_review routes dynamically via Command(goto=...) -- to "synthesis" (rejected) or END (approved/edited)

    return graph.compile(checkpointer=checkpointer)
