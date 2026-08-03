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

## Status

- M1 (scaffold) complete.
- M2 (`garmin-mcp` server) complete — all tools built and verified against real data.
- M3+ not yet started.
