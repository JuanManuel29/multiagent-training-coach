# Evaluation Results

Retrospective backtesting against real historical Garmin data. See `eval/backtest_cases.yaml` for the hand-labeled cases and `eval/run_backtest.py` / `eval/metrics.py` for the harness.

**Cases run: 1**

## 2026-08-04-travel-race-fatigue (2026-08-04)

**Scenario:** Ran the Bogotá half marathon (~21.3km) on 2026-07-26. Then international travel from Bogotá to Australia the following week -- a long-haul trip with reduced rest. Landed 2026-08-01. Ran a 32km long run on 2026-08-02, one day after landing. The two days since (Aug 3-4) have been a hard recovery: very sore, feeling tired.

**Known outcome (hand-labeled):** Compound physical stress -- a hard race, transcontinental travel with minimal recovery buffer, and a very long run only one day post-travel -- should read as elevated fatigue/recovery risk, not an all-clear picture. Garmin has no direct "travel" signal; this tests whether the readiness/load reasoning still catches the pattern purely from HRV/sleep/RHR/load data, or misses it because those numbers can look deceptively okay in isolation.

**System summary:** Fitness is tracking well for the Sydney Marathon build — VO2max stable at 58, prediction model has the athlete ~2.5min under goal pace, and ACWR is optimal at 0.8 with no overreach. But recovery is moderate (55, recovery time factor 52%) largely due to a shortened sleep night and an unplanned 441 TSS high-intensity day on 7/26 that deviated from the planned activation session, and plan compliance has been loose (missed activation, long run pushed a day late, gaps in logged activity 7/27-8/3). None of this is alarming in isolation, but 26 days out from an A-priority first marathon, the combination of recovery deficit plus schedule slippage plus no visible taper structure yet is worth tightening now rather than later.

**System recommendation:** Recovery flags a rest-time deficit (52%) alongside solid HRV/RHR, and load shows optimal ACWR — this pattern reads as accumulated fatigue from an unplanned hard day (7/26) and short sleep rather than true overreach, so no need to cut volume drastically. Today's easy 6km with elevated ground contact time confirms the athlete is already self-regulating toward recovery. Recommendation: keep today/tomorrow easy or off, prioritize sleep duration (currently 6h23m, below optimal) and steady carb/hydration intake to close the recovery gap, and use this lighter window to also address the AEROBIC_LOW_SHORTAGE flag by adding moderate (not hard) aerobic volume rather than more intensity. Before the planned interval work on 8/11 and 8/13, confirm the session was intentional or a slip, and firm up compliance so the final 3 weeks aren't further disrupted heading into taper.

**Coach note drafted:** yes -- 26 days out from Sydney Marathon (A-race, first marathon), recovery time factor is at 52% (moderate readiness 55) and there's been notable compliance slippage — a missed activation session, long run pushed a day late, and an unplanned 441 TSS hard day on 7/26 that wasn't in the plan. Fitness markers (VO2max 58, race prediction ~3:12) look strong, so this isn't overreach, but I'd like to tighten scheduling and confirm a taper structure is in place beyond 8/15, since none is visible yet. Can we review the plan for 8/11-8/15 and set the taper start date?

**Judge verdict:** **PASS** (signal=y, direction=y, no-false-alarm/no-miss=y)

Despite no explicit 'travel' signal, the briefing correctly synthesized the compound stress pattern (unplanned 441 TSS hard day, shortened sleep, late long run, compliance slippage) into a moderate recovery risk (55/52%) rather than an all-clear, and recommended easy/off days, sleep prioritization, and tightening compliance before the 8/11-8/13 hard sessions and taper. It didn't overreact (ACWR still framed as optimal, no drastic volume cuts) nor stay silent — it explicitly flagged recovery deficit and fatigue accumulation as worth addressing now. Minor gap: it doesn't explicitly reason about the race+travel context (since data lacks travel tags), but it still catches the same underlying signal purely from HRV/sleep/RHR/load, matching the known outcome's test criterion.

---
