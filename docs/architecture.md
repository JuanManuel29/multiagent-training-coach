# Architecture

See `docs/original-concept.md` for the original two-MCP-server concept this project started from.

## Key deviations from the original concept

1. **One MCP server (`garmin-mcp`), not two.** TrainingPeaks has no self-serve personal API (partner-only, business-approval-gated). In this setup, the coach's plan uploaded to TrainingPeaks syncs into Garmin Connect, so one Garmin account already holds prescribed sessions, completed activities, and physiological data. `garmin-mcp` is organized internally into three tool modules by domain — `planned`, `completed`, `physiology` — since that's how the specialist agents reason, even though it's all one underlying `garminconnect.Garmin` client/session.
2. **Race priority (A/B/C) has a manual override**, `config/races.yaml`, hand-maintained by the user. `get_upcoming_events` merges Garmin calendar data (best-effort) with this file; the file wins on conflicts, and every event is tagged with a `priority_source` field (`manual_override` / `garmin_synced` / `unknown`) so downstream reasoning is honest about provenance.
3. **Nutrition agent runs sequentially after the parallel specialist wave, not inside it.** It's heuristic-only and reasons over the Recovery/Load agents' outputs (upcoming session demand, current fatigue), so it has a real data dependency the original "5-way parallel fan-out" didn't account for.
4. **Model tiering**: `claude-sonnet-5` for the Supervisor (routing judgment), Synthesis (the explanatory value-add), and Race Readiness (taper/priority tradeoffs are judgment-heavy). `claude-haiku-4-5` for Recovery, Load, and Physio (mostly structured extraction over already-normalized tool output).

## Milestone 2 findings (resolved against the real Garmin account)

1. **Planned-session reads work well.** `client.get_scheduled_workouts(year, month)` (backed by `/calendar-service/year/{year}/month/{month-1}`) returns real TrainingPeaks-synced sessions as `calendarItems` with `itemType: "workout"`, a `workoutId`, title, sport, and date. Calling `client.get_workout_by_id(workout_id)` on each one returns the full structured workout — segments, steps, target-zone type (e.g. `pace.zone`) and bounds, end conditions — confirmed against real prescribed sessions in the athlete's plan (Spanish-language titles like "capacidad aerobica", "fondo" came through with correct pace-zone targets). This is the plan's biggest de-risked item.
2. **Race priority (A/B/C) is NOT present on synced calendar items.** Every `calendarItems` entry inspected — including ones covering an actual upcoming race date — had `isRace: null`. This confirms the `config/races.yaml` manual-override design was the right call, not over-engineering: `get_upcoming_events` merges a best-effort Garmin signal (in case some accounts/setups do set `isRace`) with the YAML file, which wins on conflicts.
3. **Activity split/drift detail**: use `client.get_activity_splits(activity_id)` → `lapDTOs`, not `get_activity_details` (which returns a ~1MB metric-by-metric time series — far more than needed). Lap-level fields (`averageSpeed`, `averageHR`, `groundContactTime`, `averageRunCadence`, etc.) are sufficient for the drift computation (`garmin_mcp/tools/completed.py`).
4. **Training readiness and training status are rich, native Garmin scores** — confirmed fields include a 0-100 readiness `score`, `level`, contributing-factor percentages (sleep, recovery time, HRV, ACWR, stress history), and, for load status, `acuteTrainingLoadDTO` (acute/chronic load, ACWR, ACWR status) plus a `trainingBalanceFeedbackPhrase` (e.g. "AEROBIC_LOW_SHORTAGE") and VO2max. The Recovery and Load agents can consume these directly rather than re-deriving anything.
5. **No auth fragility encountered** — login succeeded on the first attempt (some login strategies hit transient 429s internally but the library's own fallback chain absorbed it), no MFA prompt was required, and the cached token (`garth`-based, stored in `.garmin_tokens/`) was reused cleanly on a second run with no re-prompt. Real-world risk from unofficial-library breakage remains a standing maintenance consideration, just not one that blocked this milestone.
6. **RHR/HRV trend aggregation**: confirmed no single-call range endpoint for RHR (`get_rhr_day` is single-date, reached via `allMetrics.metricsMap.WELLNESS_RESTING_HEART_RATE`); multi-day trend tools (if added later) will need to loop per-date, as anticipated.
7. **`mcp` SDK note**: the installed `mcp` package (2.0.0) does not have `mcp.server.fastmcp.FastMCP` — that class was renamed to `MCPServer` and now lives at `mcp.server.mcpserver.MCPServer`, with the same decorator-based `.tool()` / `.run(transport)` interface.

All 11 `garmin-mcp` tools (`get_planned_sessions`, `get_upcoming_events`, `get_completed_activities`, `get_activity_details`, `get_hrv_status`, `get_sleep_summary`, `get_resting_hr`, `get_training_readiness`, `get_training_load_status`, `get_body_battery`, `get_race_predictions`) were verified end-to-end via a real MCP client/server round-trip over stdio (`scripts/inspect_mcp.py`) against the real Garmin account — the same transport `coach_agent` will use via `langchain-mcp-adapters`.

## Milestone 3 findings

1. **`mcp` version pin required.** `langchain-mcp-adapters==0.3.1` declares `mcp>=1.24.0` with no upper bound, so an unconstrained resolve picks up `mcp==2.0.0` — a very recent major version that renamed `FastMCP` to `MCPServer` (`mcp.server.mcpserver.MCPServer`) and changed the `CallToolResult` API from camelCase (`isError`, `structuredContent`) to snake_case (`is_error`, `structured_content`). `langchain-mcp-adapters` isn't compatible with it yet (`ImportError: cannot import name 'RequestContext' from 'mcp.shared.context'`). Pinned `mcp>=1.24.0,<2.0.0` in `pyproject.toml` and kept `garmin_mcp/server.py` on the stable `mcp.server.fastmcp.FastMCP` API. A real example of the "imperfect APIs / unpinned transitive dependency" integration pain the original doc called out.
2. **Two-phase specialist node pattern works well**: a LangChain (`ChatAnthropic.bind_tools`) tool-use loop against a garmin-mcp tool subset, then one raw-Anthropic-SDK `client.messages.parse(..., output_format=SpecialistReport)` call for the typed report. `ParsedMessage`'s parsed result lives at `.parsed_output` (not `.parsed`).
3. **langchain-mcp-adapters spins up a fresh stdio subprocess connection per individual tool call** (a `ListToolsRequest` + `CallToolRequest` pair each time), rather than reusing one persistent session across a node's whole tool-use loop. Functionally correct and fine at this scale (a handful of calls per specialist), but a latency/efficiency tradeoff worth knowing about if this ever needs to scale up.
4. **Recovery specialist verified end-to-end against real data** (`scripts/run_recovery_demo.py`): correctly identified recovery time (24% factor, ~55 hours accumulated) as the binding constraint on a day with otherwise-good HRV and sleep — genuinely explanatory, not a templated data dump.

## Milestone 4 findings

1. **Two-wave graph, not one 5-way fan-out.** Confirmed the design correction flagged during planning: wave 1 (`Send`-based parallel dispatch) runs Recovery/Load/Physio, which are mutually independent; a join node (`join1`) fans back in; wave 2 (another `Send`-based dispatch) runs Nutrition (always) and Race Readiness (only if `dispatch_list` includes it), both of which consume the wave-1 reports as input context rather than re-deriving anything. `langgraph.types.Send(node_name, state)` passing the *whole* state object (not a custom payload) is the right pattern here since every node reads from the same `CoachAssistantState` shape.
2. **`add_conditional_edges(source, router, path_map)`**: the `path_map` list of possible destination node names is required alongside a router that returns `Send` objects — LangGraph uses it for static graph validation even though actual routing is dynamic.
3. **Fan-in with variable dispatch works correctly**: `join2` has edges from both `nutrition` and `race_readiness`, but only waits for whichever ones were actually `Send`-dispatched that step (confirmed: a run with `race_readiness` excluded from `dispatch_list` still reached `join2`/`END` correctly without hanging on the un-dispatched edge).
4. **`ainvoke()` on a Pydantic-state graph returns a dict-like top-level object** (subscriptable, e.g. `result["dispatch_list"]`), but nested Pydantic objects inside list fields (e.g. each `SpecialistReport` in `specialist_reports`) come back as real Pydantic model instances, not dicts — attribute access (`r.specialist`), not subscripting.
5. **Structured-output token budget matters more for judgment-heavy nodes.** Race Readiness (Sonnet, synthesizing its own tool results plus two other specialists' reports) truncated mid-JSON at `max_tokens=1024`; raised the shared specialist report budget to 2048.
6. **Real data-quality catch, surfaced by the Race Readiness agent itself**: `ReadinessSnapshot` (from `get_training_readiness`) and `LoadStatusSnapshot` (from `get_training_load_status`) both expose a field with "ACWR" in the name, but they're different quantities -- one is Garmin's readiness-contribution score for the ratio (a 0-100 "how favorable" percentile), the other is the actual acute:chronic ratio value. The agent flagged them as conflicting numbers. Renamed the readiness-side field to `acwr_readiness_factor_pct` with a clarifying docstring to prevent future confusion -- a good example of why letting agents reason over real data early surfaces real schema problems.
7. **Full graph run against real data** (`scripts/run_graph_demo.py`): all 5 specialist reports (recovery, load, physio, nutrition, race_readiness) produced, schema-valid, genuinely cross-referential (Race Readiness explicitly reasoned over Recovery's and Load's findings rather than just restating them). Wall-clock ~110-130s for a full run (5 specialists x several sequential LLM+tool round-trips each, plus a per-tool-call subprocess spawn -- see Milestone 3 finding #3 on langchain-mcp-adapters' per-call session behavior).

## Milestone 5 findings

1. **The checkpointer must be the async variant.** `langgraph.checkpoint.sqlite.SqliteSaver` raises `NotImplementedError` on `aget_tuple`/etc — since the whole graph runs via `ainvoke`, the checkpointer has to be `langgraph.checkpoint.sqlite.aio.AsyncSqliteSaver`, backed by `aiosqlite`.
2. **Custom Pydantic types need an explicit msgpack allowlist.** The default checkpoint serializer (de)serializes our `Briefing`/`SpecialistReport`/etc. with a "permissive with a warning" policy that a future langgraph version will turn into a hard block (`LANGGRAPH_STRICT_MSGPACK`). Built `AsyncSqliteSaver` with an explicit `JsonPlusSerializer(allowed_msgpack_modules=[...])` in `coach_agent/checkpointer.py` rather than waiting for that to break.
3. **`interrupt()` + `Command(resume=...)` + a real checkpointer works exactly as designed, including across process restarts** — verified with genuinely separate `uv run python` process invocations (not just separate function calls in one process): a `trigger` run seeds state, hits `interrupt()`, and exits; a completely fresh process later reconnects by `thread_id`, sees the correct pending state via `aget_state`, and resumes via `Command(resume=...)`. All three resume actions work: `approved` (uses the draft as-is), `edited` (uses athlete-supplied text), and `rejected` (loops back to `synthesis` with feedback folded into the prompt, producing a revised draft and a second interrupt).
4. **Cheap mechanics testing via `aupdate_state(config, values, as_node=...)`.** Rather than paying for a full 5-specialist real-data run every time the HITL plumbing needed testing, seeded a synthetic checkpoint directly at the point right after `synthesis` would have run, then let real execution continue from there. This exercises the actual production conditional-edge and `human_review` node, just skipping the expensive upstream — genuinely useful pattern for any future interrupt/resume testing, not just this milestone (`scripts/test_hitl.py`).
5. **One real full run confirms the whole thing end-to-end** (`scripts/run_full_pipeline.py`): synthesis's real judgment call surfaced something genuinely different from what the individual specialist reports flagged — a *behavioral compliance* pattern (60% plan compliance over 11 days, substituting a hard effort for a prescribed easy day) rather than just restating the physiological flags. That's the "explanatory briefing, not a templated verdict" goal from the original doc showing up in practice. The interrupt fired, and resuming from a separate process worked identically to the synthetic test.

## Milestone 6 findings

1. **`langsmith.wrappers.wrap_anthropic` (as of `langsmith==0.10.15`) doesn't cover the GA `client.messages.parse` method** — only `.messages.create`/`.stream`, `.completions.create`, and `.beta.messages.parse`. Since every node in this project uses the stable (non-beta) `.messages.parse` for structured output, those calls were silently absent from every trace despite `LANGSMITH_TRACING=true` being set correctly — no error, no warning, just missing spans. Root-caused by reading `wrap_anthropic`'s source directly rather than assuming it worked. Fixed with an explicit `@traceable`-decorated wrapper (`coach_agent.llm.parse_structured`) around our own `.messages.parse` call sites, used everywhere instead of calling the client method directly. `get_anthropic_client()` is still wrapped with `wrap_anthropic` for the one place that calls `.messages.create` directly (`nodes/supervisor.py`'s cycle-position call).
2. **`@traceable`'s default output serialization doesn't handle `ParsedMessage` cleanly** — the raw return value includes Anthropic SDK-internal discriminated-union content-block types (`ThinkingBlock`, `ToolUseBlock`, etc.) that don't round-trip through Pydantic serialization cleanly, producing a wall of `PydanticSerializationUnexpectedValue` warnings. Fixed by having `parse_structured` return `.parsed_output` directly (the clean Pydantic model) rather than the full `ParsedMessage` — which also simplified every call site, since none of them used anything else from the response anyway.
3. **Verified parallel dispatch is real, with actual timestamps from a LangSmith trace of a full real run**: wave 1 (`recovery`, `load`, `physio`) all start within 1ms of each other and run concurrently (17-25s each, overlapping); `join1` correctly waits for the slowest branch (`load`) before proceeding. Same pattern confirmed for wave 2 (`nutrition`, `race_readiness`). This is the empirical proof of the "parallel, not sequential" claim, not just an assumption from the code structure.
4. **Confirmed correct parent/child nesting inside a real graph run**: an `Anthropic.messages.parse` run's `parent_run_id` exactly matches its calling node's own run `id` (e.g. nested directly under `synthesis`) when invoked through `build_graph()` -- LangGraph provides the ambient tracing context automatically. Standalone single-node test/demo scripts (e.g. `scripts/run_recovery_demo.py`, not run through the compiled graph) don't get that ambient context, so their LLM/tool runs show up as separate flat root traces rather than nested under one parent -- a minor cosmetic gap in throwaway test scripts only, not in the actual production path.

## Milestone 7 findings

1. **Fixture-freezing turned out to be unnecessary.** The original plan assumed backtesting would need mocked/frozen Garmin API responses for reproducibility. In practice, Garmin's date-scoped tools (`get_hrv_data(date)`, `get_training_readiness(date)`, `get_training_status(date)`, `get_activities_by_date(range)`, etc.) return genuine historical values for any past date — verified directly. So the eval harness runs the *real* graph against the *real* garmin-mcp server for a simulated past "today", via a `COACH_ASSISTANT_EVAL_DATE` env var checked in `nodes/supervisor.py` (production code never sets it — the "never let the LLM guess the date" principle still holds; this is a wall-clock override, not a model guess). Simpler and more faithful than building a fake data layer.
2. **Known, accepted limitation**: `get_upcoming_events` (`garmin_mcp/tools/planned.py`) still computes `days_until` from the *real* current date internally, not the eval override, so backtesting a race-adjacent past date can show anachronistic race-proximity info. Documented rather than engineered around, since it didn't affect the one case run so far.
3. **First real backtest case: PASS.** Case `2026-08-04-travel-race-fatigue` (Bogotá half marathon 7/26 → international travel → 32km long run 8/2, one day post-landing → hard recovery since). The known-outcome label specifically tests whether the system catches compound fatigue *without* any direct "travel" signal in Garmin's data — it has to be inferred purely from HRV/sleep/RHR/load. The LLM judge confirmed it did: the briefing synthesized an unplanned high-intensity day, shortened sleep, and load compliance slippage into a genuine (not overstated) recovery-risk flag and coach-note draft, without over-reacting on the ACWR/fitness numbers that looked fine in isolation. This is real evidence the synthesis reasoning generalizes beyond what any single specialist's raw numbers would show.
4. **Garmin auth outage encountered and worked through live**: hit a genuine multi-strategy login failure (429 rate limits *and* a Cloudflare 521 origin-down simultaneously) partway through this milestone — exactly the "auth fragility" risk flagged back in Milestone 2. Waited it out (~25 min) rather than working around it; confirms the "treat breakage as expected maintenance" guidance was the right call rather than over-engineering retry logic in the client itself.
5. **Only one case so far, not the original 8-12.** Intentionally scoped this way rather than fabricating additional historical scenarios — a fabricated "known outcome" isn't real evaluation. `eval/backtest_cases.yaml` is designed to grow incrementally as more real, hindsight-labeled weeks come to mind; see `docs/eval-results.md` for the current count.

## Milestone 8 findings

1. **Theme config nuance**: in the installed Streamlit version, `baseFontSize`, `showSidebarBorder`, and `chartCategoricalColors` are registered as top-level-`[theme]`-only options (`categories=["theme"]` in `streamlit/config.py`'s `_create_theme_options`) — they're rejected with a silent-ish warning (not an error) if placed under `[theme.light]`/`[theme.dark]`. Colors, fonts, and radius options support per-mode overrides; a handful of global options don't. Verified by reading `config.py`'s actual option registrations rather than guessing from the warning text.
2. **A CSS gradient-text bug was caught by actually looking at a screenshot, not just checking for exceptions.** Applying `background-clip: text` + `color: transparent` to a wrapping `st.container` (rather than the `h1` element itself) rendered the page title fully invisible — no error anywhere, the page just silently had a blank space where the title should be. `npx playwright screenshot` against the running app (no `chromium-cli` available in this environment) caught it immediately; scoping the rule to `.st-key-hero_title h1` fixed it. A real example of why "no exceptions" isn't the same as "renders correctly" for UI work.
3. **Streamlit's async model**: since the whole `coach_agent` graph is async (`ainvoke`/`astream`/`aget_state`) but Streamlit scripts run synchronously per rerun, each UI interaction wraps its graph call in `asyncio.run(...)` and opens/closes its own `checkpointer_cm()` connection. Simple and correct for a single-user v1; a busier multi-user deployment would want a longer-lived connection pool instead.
4. **Live per-node progress via `graph.astream(..., stream_mode="updates")`** feeds directly into `st.status()`, so the ~2 minute full-pipeline run shows real progress (which specialist just finished) rather than a blind spinner — reuses the same mechanism verified for LangSmith tracing in Milestone 6.
5. **Design choices**: custom light/dark theme (emerald/mint primary, Inter font, 12px radius, soft shadows), Material Symbols icons throughout, confidence badges color-coded per specialist report, a gradient-text hero title, fade-in animation on the briefing/HITL panels, and hover-lift transitions on report cards — all scoped via `key=`-generated `.st-key-*` classes per the Streamlit skill's guidance (native `config.toml` theming for colors/fonts, targeted CSS only for what theming can't do: animations and the gradient-text effect).
6. **Sidebar date picker is history-only, not a backdating control**: only `today` can trigger a live "Run briefing" — picking a past date without a prior run shows a message rather than a run button, since running the live graph always grounds against the real wall-clock date regardless of which thread/date the UI is browsing (the `COACH_ASSISTANT_EVAL_DATE` backdating override from Milestone 7 is deliberately eval-only, never exposed in the UI).

## Post-M8 prompt quality pass (user feedback from a real test run)

Testing the UI against real data surfaced a genuine quality issue, not a bug: specialist reports were repeating the same facts across cards (e.g. "ACWR 0.8" and "2 missed sessions" showing up verbatim in Nutrition's and Race Readiness's own findings, not just Load's), findings often read as raw data dumps rather than interpretation, and the whole briefing was long without being proportionally more useful.

1. **Added an `action` field to `SpecialistReport`** (`coach_agent/state.py`), separate from `findings` — one concrete, specific recommendation per specialist, so "what do I actually do" isn't buried in a bullet list. Every specialist prompt now explicitly asks for it (e.g. Recovery: "1-2 hours of additional passive recovery"; Nutrition: specific g/kg carb/protein targets; Race Readiness: a concrete day-by-day plan through the taper).
2. **Capped and re-purposed `findings`** in every specialist prompt: 2-3 bullets max (1-2 for Nutrition/Physio), each one sentence that *interprets* a number rather than just reporting it (e.g. "ACWR of 0.8 ... indicates under-loading, not overreach" rather than "ACWR is 0.8"). Unremarkable results now correctly produce an empty or near-empty findings/flags list instead of padding.
3. **Fixed cross-specialist redundancy at the root cause**: Nutrition and Race Readiness consume Recovery/Load as context to reason from, but the context itself included full `findings`/`flags` lists, which invited copying them back out as "new" findings. Added `coach_agent/nodes/_shared.py::format_report_context()` — a terse one-liner per report (headline + action + flags only, no raw findings) — plus an explicit instruction in both prompts: reference shared context only when adding genuinely new domain-specific interpretation, never restate it.
4. **Synthesis prompt updated** to weave in specialists' own `action` fields rather than re-deriving or re-listing their findings, and tightened length guidance (summary 2-3 sentences, recommendation 2-4, picking the 1-2 things that actually matter rather than summarizing everything).
5. **Verified against real data**: re-ran the full specialist wave post-fix. Confirmed concretely — Nutrition's findings are now genuinely nutrition-specific (glycogen/protein timing implications) rather than restating Load's acute/chronic numbers; Race Readiness's findings are taper- and pacing-specific rather than a re-list of compliance stats; every specialist produced a populated, concrete `action`; overall report length dropped noticeably while informational density went up.
6. UI (`ui/streamlit_app.py`) and the eval judge (`eval/metrics.py`) both updated to surface/use the new `action` field.

## Phase 7: coach-quality redesign (RAG grounding, plain language, coach note)

User feedback on a real test run (beyond the post-M8 pass above) raised the bar
further: findings still leaked raw Garmin data (jargon, `SCREAMING_SNAKE_CASE`
enum values), advice needed to be genuinely evidence-grounded rather than just
LLM judgment, and the "coach note" was ambiguously labeled and inconsistently
present. Full design in the plan file's Phase 7 section; findings below.

1. **Fixed the `specialist_reports` accumulation bug rather than just documenting
   it.** `Annotated[list[SpecialistReport], operator.add]` accumulates across
   separate top-level `ainvoke()` calls on a reused `thread_id` -- a retry after a
   partial-run crash would append to stale reports rather than replace them.
   Replaced the reducer with a custom one (`state._reset_or_append`) that treats
   an explicitly empty list as a reset rather than a no-op, and has
   `supervisor_node` (the first node every run hits) pass `[]` every run.
2. **Raw Garmin enum values fixed at the data boundary, not via prompt
   discipline.** `LoadStatusSnapshot.training_status_feedback` / `.acwr_status` /
   `.load_balance_feedback` were passing Garmin's raw values (e.g.
   `AEROBIC_LOW_SHORTAGE`) straight into specialist tool results, and the LLM
   sometimes echoed them verbatim into user-facing findings despite prompt
   instructions not to. Added a translation layer in
   `garmin_mcp/tools/physiology.py` (`_humanize()` + explicit phrase tables for
   known values, de-snaked lowercase fallback for anything unmapped) so no raw
   enum can reach an LLM regardless of prompt compliance.
3. **`get_body_battery` wired into `recovery.TOOLS`** -- it was a fully built,
   exposed MCP tool sitting unused. Confirmed genuinely informative in the real
   test run below: Recovery's multi-day charge/drain trend was the deciding
   signal behind its flag, not something Recovery could have surfaced from HRV/
   sleep/RHR alone.
4. **Coach note redesigned as a standing artifact, not a conditional alert.**
   Previously `coach_note_draft` (and the human-in-the-loop gate behind it) only
   fired on "notable" days, which was the direct source of the labeling
   confusion -- users couldn't tell if a missing note meant "nothing to report"
   or something else. It's now always produced by synthesis, always addressed to
   the coach specifically (though the athlete reads it too before approving),
   and always answers one question in 2-3 sentences: does anything need to
   change, and why. `_after_synthesis_router` (`coach_agent/graph.py`) always
   routes to `human_review` now -- every run gets a standing review step.
5. **Full RAG pipeline for evidence-grounded advice, running-only for v1.**
   Embeddings: Voyage AI's `voyage-4-lite` (Anthropic has no native embeddings
   API and explicitly recommends Voyage as its partner; `-lite` is the right
   cost/quality tier for a ~30-doc hand-authored corpus, no domain-specific
   Voyage model exists for sports science). Vector store: `sqlite-vec` -- already
   a transitive dependency of `langgraph-checkpoint-sqlite` (which the project
   already uses for graph checkpointing), so this added **zero new storage
   infrastructure**, only the `voyageai` client library. Corpus: 28 original,
   non-copyrighted short (150-400 word) Markdown files across 6 topics
   (`coach_agent/rag/corpus/{acwr_load,taper_periodization,hrv_recovery,
   sleep_science,biomechanics_fatigue,endurance_nutrition}/`), summarizing
   well-established, generic sports-science consensus rather than citing any
   single paper. `sqlite-vec`'s `vec0` virtual tables support partition-key and
   auxiliary (`+col`) columns directly (confirmed against the installed v0.1.9),
   so topic filtering and content storage both live in one table with no join.
   Retrieval (`coach_agent/rag/retrieve.py`) is a deterministic KNN lookup, not
   an LLM call -- query text is built from what the specialist actually gathered
   this run (its own tool-result transcript, or its context summary for
   Nutrition), so retrieval is grounded in today's real numbers, not a canned
   query. Wired into `gather_and_report()` between the tool-gathering and
   report-generation phases via a new `rag_topics` parameter; Nutrition (which
   doesn't use `gather_and_report`) calls the same `gather_evidence()` helper
   directly.
6. **`retrieve()` degrades gracefully on any embedding failure, confirmed live
   under real rate-limit pressure.** A Voyage account with no payment method on
   file is capped at 3 requests/minute -- and wave 1's three specialists
   (Recovery, Load, Physio) fire their embedding calls concurrently, with
   Recovery alone making two (HRV + sleep topics). The first real full-pipeline
   test run after wiring this up hit exactly that limit: Load's and Nutrition's
   RAG calls failed with `RateLimitError` and logged a warning, while the rest
   of that specialist's report generation proceeded normally without evidence
   grounding for that run. No specialist run crashed. This is expected,
   documented behavior on a free-tier account, not a bug -- adding a payment
   method to the Voyage account (still keeps the free per-model token
   allowance) removes it; the graceful-degradation path stays as defense either
   way.
7. **Verified against a real full pipeline run** (`scripts/run_full_pipeline.py`,
   updated for the always-review behavior): all 5 specialist reports produced,
   schema-valid, genuinely non-redundant (Nutrition's and Race Readiness's
   `action` fields were each new information, not restatements); jargon spelled
   out on first use (heart rate variability (HRV), acute:chronic workload ratio
   (ACWR)); no raw enum values in any output; Recovery's Body Battery-driven flag
   ("charging less each morning despite falling drain") was a genuinely new
   signal the pre-Phase-7 system couldn't have surfaced. The coach note matched
   the new spec exactly -- concise, two distinct concrete points (today's
   session intensity, an untested race-day fueling/pacing gap), addressed to the
   coach. Full interrupt -> `resume(action="approved")` cycle re-verified against
   this run.

## Status

- M1 (scaffold) complete.
- M2 (`garmin-mcp` server) complete — all tools built and verified against real data.
- M3 (first specialist end-to-end) complete — Recovery node verified against real data.
- M4 (supervisor + parallel dispatch) complete — full two-wave graph verified against real data.
- M5 (synthesis + human-in-the-loop) complete — interrupt/resume/persistence verified both synthetically and against a real full pipeline run.
- M6 (LangSmith observability) complete — full tracing coverage verified, including parallel-dispatch timing proof pulled directly from the LangSmith API.
- M7 (evaluation harness) complete — real retrospective backtesting against real historical Garmin data, one case run (PASS); designed to grow.
- M8 (Streamlit UI) complete — modern themed dashboard, verified visually via screenshots (empty state, populated briefing, HITL panel, expanders, light + dark mode).
- Phase 7 (coach-quality redesign: RAG grounding, plain language, redundancy,
  coach-note redesign, expanded Garmin metrics) complete — verified against a
  real full pipeline run, including the always-on human-in-the-loop review.
- M9 not yet started.
