# Coach's Assistant

A multi-agent training-readiness system: ask "Am I ready for Saturday's race?" or "How am I looking for Thursday's threshold session?" and a LangGraph supervisor dispatches specialist agents (Recovery, Load, Physio, Nutrition, Race Readiness) that reason over what your coach prescribed vs. what you actually did vs. your current physiological state, grounding their advice in a small library of sports-science principles, then synthesizes an explanatory briefing plus a concise note for your coach. The system never edits your training plan or contacts your coach directly — it drafts, and a human always approves before anything is surfaced.

This is a portfolio project demonstrating MCP tool servers, LangGraph multi-agent orchestration with parallel dispatch, retrieval-augmented generation over an original evidence corpus, human-in-the-loop workflows, and agent evaluation via retrospective backtesting.

## Architecture

```
User query
   -> Supervisor (grounds today's date, training-cycle position, next race)
   -> wave 1, parallel: Recovery, Load, Physio (mutually independent)
        each: gather via garmin-mcp tools -> retrieve relevant evidence (RAG) -> structured report
   -> wave 2, parallel: Nutrition (heuristic, no data feed of its own) + Race Readiness (if a race is upcoming)
        both consume wave 1's reports rather than re-deriving data; both also retrieve evidence
   -> Synthesis (explanatory briefing + a coach-facing note, not just a verdict)
   -> human-in-the-loop review gate, every run (approve / edit / reject the coach note)
```

Every specialist writes for a knowledgeable-but-not-a-physiologist reader: jargon (heart rate variability, acute:chronic workload ratio, etc.) is spelled out on first use, and raw Garmin status codes are translated to plain language at the data layer — before they ever reach an LLM — rather than relying on prompt discipline alone.

### A real-world constraint that shaped the design

TrainingPeaks has no self-serve personal API. In practice, a coach's plan uploaded to TrainingPeaks syncs into Garmin Connect, so one Garmin account already holds prescribed sessions, completed activities, and physiological data (heart rate variability, sleep, resting heart rate, Body Battery energy reserve, Garmin's own training-readiness and training-load-status scores). Rather than building against an API that doesn't exist for individual use, this project uses a single `garmin-mcp` server, organized internally by domain (planned / completed / physiology). Race priority (A/B/C), which may not survive the TrainingPeaks-to-Garmin sync, is tracked in a hand-maintained `config/races.yaml` override.

## Evidence-grounded reasoning (RAG)

Specialist advice isn't just LLM judgment against raw numbers — it's grounded in a small, original corpus of sports-science principles (`coach_agent/rag/corpus/`, 28 hand-written Markdown files across six topics: acute:chronic workload ratio & load-spike injury risk, taper design & periodization, heart rate variability & autonomic recovery, sleep science, fatigue-driven biomechanics, and endurance nutrition). Content is running-focused for now and summarizes well-established, generic consensus in the author's own words — never a reproduction of copyrighted text, never citing a single paper as if it were the definitive source.

The retrieval step is deterministic (a plain vector-similarity search, not an extra LLM call), so it adds no meaningful latency or cost: each specialist embeds its own gathered tool-result summary as the query, retrieves the most relevant principles for its topic, and folds them into its reasoning — grounded in what was actually observed that day, not a canned lookup. Embeddings are handled by Voyage AI (`voyage-4-lite` — Anthropic has no embeddings model of its own and recommends Voyage as its embeddings partner); the vector store is `sqlite-vec`, which the project was already pulling in transitively via `langgraph-checkpoint-sqlite`, so this added zero new storage infrastructure, just the `voyageai` client. If the Voyage call fails for any reason (including hitting a free-tier rate limit — 3 requests/minute without a payment method on file, and multiple specialists can query concurrently), retrieval degrades gracefully to "no evidence this run" rather than failing the specialist.

## Status

Following a phased build (see `docs/architecture.md` for detailed findings from every phase):

- [x] M1 — Project scaffold
- [x] M2 — `garmin-mcp` server + MCP Inspector verification
- [x] M3 — First specialist agent end-to-end
- [x] M4 — Supervisor + parallel dispatch
- [x] M5 — Synthesis + human-in-the-loop
- [x] M6 — LangSmith observability
- [x] M7 — Evaluation harness (retrospective backtesting)
- [x] M8 — Streamlit UI
- [x] Phase 7 — Coach-quality redesign: RAG evidence grounding, plain-language rewrite, redundancy elimination, coach-note redesign, expanded Garmin metrics
- [x] Motion polish — Apple-inspired scroll-reveal, parallax accent, and micro-interactions (now `legacy/streamlit_app/motion.py`), `prefers-reduced-motion`-aware
- [~] M9 — Web app rebuild in progress: FastAPI backend (`backend/`) + Next.js/Tailwind/Motion frontend (`frontend/`) replacing the Streamlit UI (moved to `legacy/streamlit_app/`). Design direction in `DESIGN.md`, research in `design-research.md`. Landing page and the briefing/HITL view are built, build/lint clean, and have been through two rounds of direct-use polish (color system, typography, page-transition and scroll-reveal motion, copy fixes); deployment not yet done.

## Setup

```bash
uv sync
cp .env.example .env   # fill in ANTHROPIC_API_KEY, GARMIN_EMAIL, GARMIN_PASSWORD, LANGSMITH_API_KEY, VOYAGE_API_KEY
```

Edit `config/races.yaml` with your real upcoming races and priorities.

Build the RAG evidence store (embeds the corpus with Voyage AI into a local `data/rag.sqlite`; re-run any time `coach_agent/rag/corpus/` changes):

```bash
uv run python -m coach_agent.rag.ingest
```

This is recommended, not strictly required — if skipped (or if `VOYAGE_API_KEY` is unset/rate-limited), specialists still run and produce full reports, just without the evidence-grounding context.

## Running the app

The product is now a Next.js web app talking to a FastAPI backend over HTTP + SSE, instead of the original single-process Streamlit app (still available, see "Legacy Streamlit UI" below).

**Backend** (wraps the same `coach_agent` graph, from the repo root):

```bash
uv run uvicorn backend.app.main:app --reload --port 8000
```

**Frontend** (from `frontend/`, first run only needs `npm install`):

```bash
cd frontend
npm install
cp .env.local.example .env.local   # only if you're not using the default localhost:8000
npm run dev
```

Open `http://localhost:3000`. Pick a date (defaults to today) and run today's briefing from `/app`. Synthesis always produces a note addressed to your coach — either what should change and why, or confirmation that things are fine as-is — and every run pauses at a standing review step (approve / edit / reject) before that note is considered final. Nothing is ever sent automatically; there is no send integration at all, only a draft you could copy to your coach yourself.

### Legacy Streamlit UI

The original Streamlit UI is kept at `legacy/streamlit_app/` as a fallback/reference while the web app matures:

```bash
uv run streamlit run legacy/streamlit_app/streamlit_app.py
```

(or `streamlit run legacy/streamlit_app/streamlit_app.py` if your virtual environment is already active.) The app opens at `http://localhost:8501`.

## Evaluation

Retrospective backtesting against real historical Garmin data (`eval/`), not synthetic scenarios — see `docs/eval-results.md` for cases run so far and their LLM-judged verdicts. Intentionally small-scale and growing incrementally; most portfolio agent projects skip evaluation entirely, so having any real methodology here is the point.

## Scope notes

- The Nutrition agent is heuristic-only (general sports-nutrition guidance scaled to upcoming training demand, reasoning over the Recovery/Load reports plus retrieved evidence) — it is not personalized dietary advice.
- The RAG evidence corpus currently covers running only; cycling and swimming are out of scope for now but the retrieval pipeline is sport-agnostic and could extend to either.
- The system drafts a coach note every run; it never sends anything without explicit human approval, and has no mechanism to send anything at all — approval produces a final draft, not a delivered message.
- Single-user, no auth — a deliberate v1 scope choice, not an oversight. Testing against a different Garmin account requires clearing `.garmin_tokens/` and `data/checkpoints.sqlite` and updating `config/races.yaml` (see `docs/architecture.md`).
