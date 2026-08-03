# Architecture

See `docs/original-concept.md` for the original two-MCP-server concept this project started from.

## Key deviations from the original concept

1. **One MCP server (`garmin-mcp`), not two.** TrainingPeaks has no self-serve personal API (partner-only, business-approval-gated). In this setup, the coach's plan uploaded to TrainingPeaks syncs into Garmin Connect, so one Garmin account already holds prescribed sessions, completed activities, and physiological data. `garmin-mcp` is organized internally into three tool modules by domain — `planned`, `completed`, `physiology` — since that's how the specialist agents reason, even though it's all one underlying `garminconnect.Garmin` client/session.
2. **Race priority (A/B/C) has a manual override**, `config/races.yaml`, hand-maintained by the user. `get_upcoming_events` merges Garmin calendar data (best-effort) with this file; the file wins on conflicts, and every event is tagged with a `priority_source` field (`manual_override` / `garmin_synced` / `unknown`) so downstream reasoning is honest about provenance.
3. **Nutrition agent runs sequentially after the parallel specialist wave, not inside it.** It's heuristic-only and reasons over the Recovery/Load agents' outputs (upcoming session demand, current fatigue), so it has a real data dependency the original "5-way parallel fan-out" didn't account for.
4. **Model tiering**: `claude-sonnet-5` for the Supervisor (routing judgment), Synthesis (the explanatory value-add), and Race Readiness (taper/priority tradeoffs are judgment-heavy). `claude-haiku-4-5` for Recovery, Load, and Physio (mostly structured extraction over already-normalized tool output).

## Open risks (being verified in Milestone 2 against the real Garmin account)

1. **Planned-session read reliability** — no confirmed public `garminconnect` method for arbitrary calendar-range reads. Fallback if it doesn't pan out: documented manual/CSV import for planned sessions.
2. **Activity split/drift detail method** — the exact call for per-split pace/power drift, cadence, ground contact time needs confirming via the MCP Inspector.
3. **`garminconnect`/`garth` auth fragility** — the unofficial library has had real, recent MFA-login breakage reports. Versions are pinned; treat breakage as expected maintenance, not a surprise.
4. **No confirmed single-call range method for RHR/HRV trends** — likely requires client-side looping/aggregation over per-date calls.

This section will be updated with findings once Milestone 2 is complete.

## Status

- M1 (scaffold) complete.
- M2+ not yet started.
