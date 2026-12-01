# Coach's Assistant

A multi-agent training-readiness system: ask "Am I ready for Saturday's race?" or "How am I looking for Thursday's threshold session?" and a LangGraph supervisor dispatches a team of specialist agents (Recovery, Load, Physio, Nutrition, Race Readiness) that each reason over what your coach prescribed vs. what you actually did vs. your current physiological state, then synthesize an explanatory briefing plus a concise note for your coach. The system never edits your training plan or contacts your coach directly — it drafts, and a human always approves before anything is surfaced.

This is a portfolio project demonstrating **multi-agent orchestration** with LangGraph: a supervisor dispatching independent specialist agents in parallel waves, each gathering its own data via MCP tool servers, grounding its reasoning in a retrieved evidence corpus, and feeding a synthesis step that produces one coherent briefing — all gated by a human-in-the-loop review before anything is considered final.

## How it works

```text
User query
   -> Supervisor (grounds today's date, training-cycle position, next race)
   -> wave 1, parallel: Recovery, Load, Physio (mutually independent)
        each: gather via garmin-mcp tools -> retrieve relevant evidence (RAG) -> structured report
   -> wave 2, parallel: Nutrition (heuristic, no data feed of its own) + Race Readiness (if a race is upcoming)
        both consume wave 1's reports rather than re-deriving data; both also retrieve evidence
   -> Synthesis (explanatory briefing + a coach-facing note, not just a verdict)
   -> human-in-the-loop review gate, every run (approve / edit / reject the coach note)
```

Each specialist is an independent agent with its own tools and its own slice of reasoning; the supervisor dispatches them concurrently where their reasoning doesn't depend on each other, and sequentially where it does (Nutrition and Race Readiness consume what Recovery/Load/Physio already found, rather than re-deriving it). Synthesis is a separate step again — it doesn't re-read raw data, only the specialists' structured reports — so the final briefing is an explanation of *why*, not just a pass-through verdict.

Every specialist writes for a knowledgeable-but-not-a-physiologist reader: jargon (heart rate variability, acute:chronic workload ratio, etc.) is spelled out on first use, and raw Garmin status codes are translated to plain language at the data layer — before they ever reach an LLM — rather than relying on prompt discipline alone.

### Data source

A coach's plan uploaded to TrainingPeaks syncs into Garmin Connect, so one Garmin account already holds prescribed sessions, completed activities, and physiological data (heart rate variability, sleep, resting heart rate, Body Battery energy reserve, Garmin's own training-readiness and training-load-status scores). This project uses a single `garmin-mcp` server, organized internally by domain (planned / completed / physiology), as the one data source every specialist gathers from. Race priority (A/B/C) is tracked in a hand-maintained `config/races.yaml` override.

## Evidence-grounded reasoning (RAG)

Specialist advice isn't just LLM judgment against raw numbers — it's grounded in a small, original corpus of sports-science principles (`coach_agent/rag/corpus/`, 28 hand-written Markdown files across six topics: acute:chronic workload ratio & load-spike injury risk, taper design & periodization, heart rate variability & autonomic recovery, sleep science, fatigue-driven biomechanics, and endurance nutrition). Content is running-focused for now and summarizes well-established, generic consensus in the author's own words — never a reproduction of copyrighted text, never citing a single paper as if it were the definitive source.

The retrieval step is deterministic (a plain vector-similarity search, not an extra LLM call), so it adds no meaningful latency or cost: each specialist embeds its own gathered tool-result summary as the query, retrieves the most relevant principles for its topic, and folds them into its reasoning — grounded in what was actually observed that day, not a canned lookup. Embeddings are handled by Voyage AI (`voyage-4-lite`); the vector store is `sqlite-vec`. If the embedding call fails for any reason (including a free-tier rate limit), retrieval degrades gracefully to "no evidence this run" rather than failing the specialist.

## The app

A Next.js frontend talks to a FastAPI backend over HTTP + SSE, so a run streams in live: each specialist's progress shows as it completes, not just a final spinner-to-result jump. Pick a date (defaults to today), run the briefing, and get a verdict-led summary, a per-specialist breakdown, and a drafted coach note. Synthesis always produces that note — either what should change and why, or confirmation that things are fine as-is — and every run pauses at a standing review step (approve / edit / reject) before the note is considered final. Nothing is ever sent automatically; there is no send integration at all, only a draft you could copy to your coach yourself.

## Evaluation

Retrospective backtesting against real historical Garmin data (`eval/`), not synthetic scenarios — see `docs/eval-results.md` for cases run so far and their LLM-judged verdicts. Intentionally small-scale and growing incrementally; most portfolio agent projects skip evaluation entirely, so having any real methodology here is the point.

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

**Backend** (wraps the `coach_agent` graph, from the repo root):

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

Open `http://localhost:3000`.

## Scope notes

- The Nutrition agent is heuristic-only (general sports-nutrition guidance scaled to upcoming training demand, reasoning over the Recovery/Load reports plus retrieved evidence) — it is not personalized dietary advice.
- The RAG evidence corpus currently covers running only; cycling and swimming are out of scope for now but the retrieval pipeline is sport-agnostic and could extend to either.
- The system drafts a coach note every run; it never sends anything without explicit human approval, and has no mechanism to send anything at all — approval produces a final draft, not a delivered message.
- Single-user, no auth — a deliberate v1 scope choice, not an oversight.
