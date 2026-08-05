"""Coach's Assistant -- Streamlit UI (Milestone 8).

Single-page app: pick a date, run or view that day's briefing, and act on any
coach-note draft through an explicit approve / edit / reject gate wired to the
graph's interrupt() checkpoint. Read-only/single-user for v1, per the project
plan -- no auth, one browser session at a time.
"""
from __future__ import annotations

import asyncio
from datetime import date

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from coach_agent.checkpointer import checkpointer_cm  # noqa: E402
from coach_agent.graph import build_graph  # noqa: E402
from coach_agent.state import Briefing, SpecialistReport  # noqa: E402
from langgraph.types import Command  # noqa: E402

st.set_page_config(
    page_title="Coach's Assistant",
    page_icon=":material/monitoring:",
    layout="wide",
)

SPECIALIST_META = {
    "recovery": (":material/bedtime:", "Recovery"),
    "load": (":material/fitness_center:", "Load"),
    "physio": (":material/directions_run:", "Physio"),
    "nutrition": (":material/nutrition:", "Nutrition"),
    "race_readiness": (":material/flag:", "Race readiness"),
}
CONFIDENCE_COLOR = {"high": "green", "medium": "orange", "low": "red"}
NODE_LABELS = {
    "supervisor": "Grounding today's context",
    "recovery": "Recovery specialist",
    "load": "Load specialist",
    "physio": "Physio specialist",
    "nutrition": "Nutrition specialist",
    "race_readiness": "Race readiness specialist",
    "join1": "Wave 1 complete",
    "join2": "Wave 2 complete",
    "synthesis": "Synthesizing the briefing",
    "human_review": "Awaiting your review",
}


def thread_id_for(d: date) -> str:
    return f"ui-{d.isoformat()}"


# ---------------------------------------------------------------------------
# Async <-> Streamlit bridge. Every graph interaction opens its own
# checkpointer connection and closes it before returning -- simple and
# correct for a single-user v1, at the cost of a little connection overhead
# per interaction.
# ---------------------------------------------------------------------------


async def _get_state(thread_id: str):
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        config = {"configurable": {"thread_id": thread_id}}
        return await graph.aget_state(config)


async def _run_graph(thread_id: str, status: "st.delta_generator.DeltaGenerator"):
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        config = {"configurable": {"thread_id": thread_id}}
        async for chunk in graph.astream({"thread_id": thread_id}, config, stream_mode="updates"):
            for node_name in chunk:
                label = NODE_LABELS.get(node_name, node_name)
                status.update(label=label)
                status.write(f":material/check_circle: {label}")
        return await graph.aget_state(config)


async def _resume_graph(thread_id: str, resume_value: dict, status: "st.delta_generator.DeltaGenerator"):
    async with checkpointer_cm() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        config = {"configurable": {"thread_id": thread_id}}
        async for chunk in graph.astream(Command(resume=resume_value), config, stream_mode="updates"):
            for node_name in chunk:
                label = NODE_LABELS.get(node_name, node_name)
                status.update(label=label)
                status.write(f":material/check_circle: {label}")
        return await graph.aget_state(config)


def get_state(thread_id: str):
    return asyncio.run(_get_state(thread_id))


def run_graph(thread_id: str, status) -> None:
    asyncio.run(_run_graph(thread_id, status))


def resume_graph(thread_id: str, resume_value: dict, status) -> None:
    asyncio.run(_resume_graph(thread_id, resume_value, status))


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def inject_animation_css() -> None:
    st.html(
        """
        <style>
        @keyframes coach-fade-up {
            from { opacity: 0; transform: translateY(10px); }
            to   { opacity: 1; transform: translateY(0); }
        }
        .st-key-briefing_panel, .st-key-hitl_panel {
            animation: coach-fade-up 0.45s ease-out;
        }
        .st-key-briefing_panel [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-report_grid [data-testid="stVerticalBlockBorderWrapper"] {
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .st-key-briefing_panel [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .st-key-report_grid [data-testid="stVerticalBlockBorderWrapper"]:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.10);
        }
        .st-key-hero_title h1 {
            background: linear-gradient(90deg, #10B981, #3B82F6 80%);
            -webkit-background-clip: text;
            background-clip: text;
            -webkit-text-fill-color: transparent;
            color: transparent;
        }
        </style>
        """
    )


def render_specialist_report(report: SpecialistReport) -> None:
    icon, label = SPECIALIST_META.get(report.specialist, (":material/person:", report.specialist))
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**{icon} {label}**")
            st.badge(report.confidence, color=CONFIDENCE_COLOR.get(report.confidence, "gray"))
        st.caption(report.headline)
        if report.action:
            st.markdown(f":material/arrow_forward: **{report.action}**")
        if report.findings or report.flags:
            with st.expander("Details", icon=":material/list:"):
                for f in report.findings:
                    st.markdown(f"- {f}")
                if report.flags:
                    st.markdown("**Flags**")
                    for fl in report.flags:
                        st.warning(fl, icon=":material/flag:")


def render_briefing(briefing: Briefing) -> None:
    with st.container(key="briefing_panel"):
        with st.container(border=True):
            st.markdown("#### :material/summarize: Summary")
            st.write(briefing.summary)
            st.markdown("#### :material/lightbulb: Recommendation")
            st.write(briefing.recommendation)

        st.markdown("#### :material/groups: Specialist reports")
        with st.container(key="report_grid"):
            cols = st.columns(2)
            for i, report in enumerate(briefing.specialist_reports):
                with cols[i % 2]:
                    render_specialist_report(report)


def render_hitl_panel(thread_id: str, coach_note_draft: str) -> None:
    with st.container(key="hitl_panel"):
        with st.container(border=True):
            st.markdown("#### :material/mail: Note for your coach -- review before sending")
            st.caption(
                "Written for your coach, but you and your coach can both read it. It says whether "
                "anything about the plan should change, or that things are fine as-is. Nothing is "
                "sent without your explicit approval below."
            )
            st.info(coach_note_draft)

            mode = st.session_state.setdefault(f"hitl_mode_{thread_id}", None)

            if mode is None:
                with st.container(horizontal=True):
                    if st.button("Approve", icon=":material/check:", type="primary", key=f"approve_{thread_id}"):
                        st.session_state[f"hitl_mode_{thread_id}"] = "approve"
                        st.rerun()
                    if st.button("Edit", icon=":material/edit:", key=f"edit_{thread_id}"):
                        st.session_state[f"hitl_mode_{thread_id}"] = "edit"
                        st.rerun()
                    if st.button("Reject", icon=":material/close:", key=f"reject_{thread_id}"):
                        st.session_state[f"hitl_mode_{thread_id}"] = "reject"
                        st.rerun()

            elif mode == "approve":
                status = st.status("Approving...", state="running")
                resume_graph(thread_id, {"action": "approved"}, status)
                status.update(label="Approved", state="complete")
                st.session_state.pop(f"hitl_mode_{thread_id}", None)
                st.rerun()

            elif mode == "edit":
                edited = st.text_area("Edit the note before sending", value=coach_note_draft, key=f"edited_text_{thread_id}")
                with st.container(horizontal=True):
                    if st.button("Send edited version", icon=":material/send:", type="primary", key=f"send_edit_{thread_id}"):
                        status = st.status("Sending edited note...", state="running")
                        resume_graph(thread_id, {"action": "edited", "edited_text": edited}, status)
                        status.update(label="Sent", state="complete")
                        st.session_state.pop(f"hitl_mode_{thread_id}", None)
                        st.rerun()
                    if st.button("Cancel", key=f"cancel_edit_{thread_id}"):
                        st.session_state.pop(f"hitl_mode_{thread_id}", None)
                        st.rerun()

            elif mode == "reject":
                feedback = st.text_input(
                    "What should change? (revises and asks for review again)",
                    key=f"reject_feedback_{thread_id}",
                )
                with st.container(horizontal=True):
                    if st.button("Reject & revise", icon=":material/refresh:", type="primary", key=f"send_reject_{thread_id}"):
                        status = st.status("Revising the note...", state="running", expanded=True)
                        resume_graph(thread_id, {"action": "rejected", "feedback": feedback}, status)
                        status.update(label="Revised", state="complete")
                        st.session_state.pop(f"hitl_mode_{thread_id}", None)
                        st.rerun()
                    if st.button("Cancel", key=f"cancel_reject_{thread_id}"):
                        st.session_state.pop(f"hitl_mode_{thread_id}", None)
                        st.rerun()


def render_final_note(final_note: str, human_decision: str | None) -> None:
    verb = {"approved": "Approved", "edited": "Approved (edited)"}.get(human_decision or "", "Sent")
    st.success(f"{verb} -- this is what would go to your coach:", icon=":material/check_circle:")
    st.write(final_note)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

inject_animation_css()

with st.container(key="hero_title"):
    st.title(":material/monitoring: Coach's Assistant")
st.caption("A second set of eyes on your training -- reasons over what was prescribed, what you actually did, and how your body is doing.")

with st.sidebar:
    st.markdown("**Briefing date**")
    selected_date = st.date_input(
        "Briefing date",
        value=date.today(),
        max_value=date.today(),
        label_visibility="collapsed",
    )
    st.caption(f"Thread: `{thread_id_for(selected_date)}`")
    st.divider()
    st.caption("Coach's Assistant -- portfolio project")
    st.caption("Never sends anything without explicit approval.")

thread_id = thread_id_for(selected_date)

with st.skeleton(height=80):
    snapshot = get_state(thread_id)

briefing_dict = snapshot.values.get("briefing") if snapshot.values else None
briefing = Briefing(**briefing_dict) if isinstance(briefing_dict, dict) else briefing_dict
pending_review = snapshot.next == ("human_review",)
final_note = snapshot.values.get("final_note") if snapshot.values else None
human_decision = snapshot.values.get("human_decision") if snapshot.values else None

if final_note:
    render_final_note(final_note, human_decision)
    if briefing:
        render_briefing(briefing)
elif pending_review and briefing:
    render_briefing(briefing)
    render_hitl_panel(thread_id, briefing.coach_note_draft)
elif briefing:
    render_briefing(briefing)
elif selected_date == date.today():
    st.write("")
    with st.container(horizontal_alignment="center"):
        st.caption("No briefing yet for today.")
        if st.button("Run today's briefing", icon=":material/play_arrow:", type="primary"):
            status = st.status("Starting up...", state="running", expanded=True)
            run_graph(thread_id, status)
            status.update(label="Briefing ready", state="complete")
            st.rerun()
else:
    st.write("")
    with st.container(horizontal_alignment="center"):
        st.caption("No briefing was run on this date. Only today's briefing can be run live.")
