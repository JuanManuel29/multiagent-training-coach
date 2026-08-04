# Coach's Assistant

A multi-agent training-readiness system: ask "Am I ready for Saturday's race?" or "How am I looking for Thursday's threshold session?" and a LangGraph supervisor dispatches specialist agents (Recovery, Load, Physio, Nutrition, Race Readiness) that reason over what your coach prescribed vs. what you actually did vs. your current physiological state, then synthesizes an explanatory briefing. The system never edits your training plan or contacts your coach directly — it drafts, and a human always approves before anything is surfaced.

This is a portfolio project demonstrating MCP tool servers, LangGraph multi-agent orchestration with parallel dispatch, human-in-the-loop workflows, and agent evaluation via retrospective backtesting.

## Architecture

```
User query
   -> Supervisor (grounds today's date, training-cycle position, next race)
   -> wave 1, parallel: Recovery, Load, Physio (mutually independent)
   -> wave 2, parallel: Nutrition (heuristic, no data feed) + Race Readiness (if a race is upcoming)
        both consume wave 1's reports rather than re-deriving data
   -> Synthesis (explanatory briefing, not just a verdict)
   -> conditional human-in-the-loop gate (only when a coach-note draft is warranted)
```

### A real-world constraint that shaped the design

TrainingPeaks has no self-serve personal API. In practice, a coach's plan uploaded to TrainingPeaks syncs into Garmin Connect, so one Garmin account already holds prescribed sessions, completed activities, and physiological data (HRV, sleep, resting HR, Garmin's own training-readiness and training-load-status scores). Rather than building against an API that doesn't exist for individual use, this project uses a single `garmin-mcp` server, organized internally by domain (planned / completed / physiology). Race priority (A/B/C), which may not survive the TrainingPeaks-to-Garmin sync, is tracked in a hand-maintained `config/races.yaml` override.

## Status

Following a phased build (see `docs/architecture.md` as it fills in):

- [x] M1 — Project scaffold
- [x] M2 — `garmin-mcp` server + MCP Inspector verification
- [x] M3 — First specialist agent end-to-end
- [x] M4 — Supervisor + parallel dispatch
- [x] M5 — Synthesis + human-in-the-loop
- [x] M6 — LangSmith observability
- [x] M7 — Evaluation harness (retrospective backtesting)
- [x] M8 — Streamlit UI
- [ ] M9 — Deployment + full portfolio writeup

## Setup

```bash
uv sync
cp .env.example .env   # fill in ANTHROPIC_API_KEY, GARMIN_EMAIL, GARMIN_PASSWORD, LANGSMITH_API_KEY
```

Edit `config/races.yaml` with your real upcoming races and priorities.

## Running the UI

```bash
streamlit run ui/streamlit_app.py
```

Pick a date in the sidebar (defaults to today) and run today's briefing. If synthesis drafts a coach note, an explicit approve / edit / reject panel appears — nothing is ever sent automatically.

## Evaluation

Retrospective backtesting against real historical Garmin data (`eval/`), not synthetic scenarios — see `docs/eval-results.md` for cases run so far and their LLM-judged verdicts. Intentionally small-scale and growing incrementally; most portfolio agent projects skip evaluation entirely, so having any real methodology here is the point.

## Scope notes

- The Nutrition agent is heuristic-only (general sports-nutrition guidance scaled to upcoming training demand) — it is not personalized dietary advice.
- The system drafts coach notes; it never sends anything without explicit human approval.
