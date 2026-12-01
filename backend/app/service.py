"""Graph orchestration for the API layer. Mirrors the async <-> bridge the
Streamlit UI used (legacy/streamlit_app/streamlit_app.py): every interaction
opens its own checkpointer connection via checkpointer_cm() and closes it
before returning, simple and correct for a single-user v1.
"""
from __future__ import annotations

import json
from datetime import date
from typing import Any, AsyncIterator

from langgraph.types import Command

from coach_agent.checkpointer import checkpointer_cm
from coach_agent.graph import build_graph
from coach_agent.state import Briefing

from .schemas import BriefingStateResponse

# Coach-voice status copy, keyed by graph node name. Shown while that node is
# actually running / once it's actually finished -- real per-task events from
# LangGraph's own stream_mode="tasks" (see _stream below), never a timer.
# join1/join2 (pure graph plumbing, no user-meaningful work) are deliberately
# left out and skipped entirely rather than given a label.
AGENT_START_LABELS = {
    "supervisor": "Getting today's context",
    "recovery": "Checking how well you slept",
    "load": "Looking at this week's training load",
    "physio": "Watching your running form for drift",
    "nutrition": "Scaling fueling to this week's demand",
    "race_readiness": "Checking taper and race readiness",
    "synthesis": "Building your recommendation",
    "human_review": "Awaiting your review",
}

AGENT_DONE_LABELS = {
    "supervisor": "Got today's context",
    "recovery": "Recovery checked",
    "load": "Load checked",
    "physio": "Running form checked",
    "nutrition": "Fueling plan ready",
    "race_readiness": "Race readiness checked",
    "synthesis": "Recommendation ready",
    "human_review": "Ready for your review",
}

_SKIP_NODES = {"join1", "join2"}


def thread_id_for(briefing_date: date) -> str:
    return f"ui-{briefing_date.isoformat()}"


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def get_briefing_state(briefing_date: date) -> BriefingStateResponse:
    thread_id = thread_id_for(briefing_date)
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = await graph.aget_state(config)
        return _to_response(thread_id, briefing_date, snapshot)


def _to_response(thread_id: str, briefing_date: date, snapshot) -> BriefingStateResponse:
    values = snapshot.values or {}
    briefing_dict = values.get("briefing")
    briefing = Briefing(**briefing_dict) if isinstance(briefing_dict, dict) else briefing_dict
    final_note = values.get("final_note")
    human_decision = values.get("human_decision")
    pending_review = snapshot.next == ("human_review",)

    if final_note:
        status = "complete"
    elif pending_review and briefing:
        status = "pending_review"
    else:
        status = "empty"

    return BriefingStateResponse(
        thread_id=thread_id,
        date=briefing_date.isoformat(),
        status=status,
        briefing=briefing,
        final_note=final_note,
        human_decision=human_decision,
    )


async def _stream(briefing_date: date, graph_input: Any) -> AsyncIterator[str]:
    """stream_mode="tasks" gives a genuine start event (has "input", no "result")
    and finish event (has "result", plus "error" if that task failed) per graph
    node/Send-task, confirmed empirically against a real run (fires for every
    node, not just Send-dispatched specialists; human_review's own finish event
    carries the interrupt payload in "interrupts", there's no separate
    "__interrupt__" key the way stream_mode="updates" had). A per-agent failure
    (chunk["error"] set) is surfaced as a scoped "agent_error" event so the
    frontend can mark just that tile as failed rather than losing the whole
    run; only a failure outside any task (e.g. the checkpointer itself) hits
    the outer except and ends the stream.
    """
    thread_id = thread_id_for(briefing_date)
    try:
        async with checkpointer_cm() as checkpointer:
            graph = build_graph(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": thread_id}}
            async for _mode, chunk in graph.astream(graph_input, config, stream_mode=["tasks"]):
                node_name = chunk.get("name")
                if node_name is None or node_name in _SKIP_NODES:
                    continue
                if "result" in chunk:
                    error = chunk.get("error")
                    if error:
                        yield _sse("agent_error", {"node": node_name, "message": str(error)})
                    else:
                        label = AGENT_DONE_LABELS.get(node_name, node_name)
                        yield _sse("agent_finished", {"node": node_name, "label": label})
                else:
                    label = AGENT_START_LABELS.get(node_name, node_name)
                    yield _sse("agent_started", {"node": node_name, "label": label})
            snapshot = await graph.aget_state(config)
            response = _to_response(thread_id, briefing_date, snapshot)
            yield _sse("done", response.model_dump())
    except Exception as exc:  # surfaced to the client as a terminal SSE event
        yield _sse("error", {"message": str(exc)})


def stream_run(briefing_date: date) -> AsyncIterator[str]:
    return _stream(briefing_date, {"thread_id": thread_id_for(briefing_date)})


def stream_resume(briefing_date: date, resume_value: dict[str, Any]) -> AsyncIterator[str]:
    return _stream(briefing_date, Command(resume=resume_value))
