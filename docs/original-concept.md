# Coach's Assistant — Multi-Agent Training Readiness System (original concept)

> This is the original planning document that kicked off the project, preserved for reference. See the top-level README and `docs/architecture.md` for how the actual build deviates from it (most notably: a single `garmin-mcp` server instead of separate TrainingPeaks/Garmin servers, since TrainingPeaks has no self-serve personal API and syncs into Garmin Connect instead).

**A portfolio project demonstrating agentic AI engineering: MCP tool servers, LangGraph multi-agent orchestration, human-in-the-loop workflows, and evaluation.**

---

## 1. Concept

An on-demand multi-agent system that answers questions like *"How am I looking for Thursday's threshold session?"* or *"Am I ready for Saturday's race?"* by reasoning across:

- **What the coach prescribed** (past and upcoming sessions, races — from TrainingPeaks)
- **What was actually executed** (completed sessions — from TrainingPeaks/Garmin)
- **Current physiological state** (HRV, sleep, resting HR, training load — from Garmin)

The system does not replace the coach or edit the plan. It acts as a second set of eyes that can flag mismatches between what's prescribed and what the athlete's body is currently able to absorb, and can draft a note to the coach for the athlete to review and send — never sending anything autonomously.

This is not a scheduled job. It is a stateless-entry, context-aware agent: every query starts by grounding itself in "where are we right now" (today's date, current point in the training cycle, proximity to next race) before reasoning.

---

## 2. Why this project is a strong portfolio piece

| Skill being demonstrated | Where it shows up |
|---|---|
| MCP server design | Two purpose-built MCP servers (TrainingPeaks, Garmin) with clean tool boundaries |
| LangGraph multi-agent orchestration | Supervisor + specialist sub-agents, conditional routing, parallel dispatch |
| Dynamic planning (not scripted) | Agent must self-determine temporal context and which specialists are relevant per query |
| Human-in-the-loop | Draft-and-approve pattern before any output leaves the system |
| Evaluation | Backtesting against historical weeks with known outcomes |
| Observability | Full trace of multi-agent reasoning via LangSmith |
| Real-world integration pain | OAuth, token refresh, rate limits, imperfect APIs |

---

## 3. Architecture Overview (original)

```
User Query (chat) — "Am I ready for Saturday's race?"
        |
        v
Supervisor Agent
  - Grounds context (date, cycle, next race/session)
  - Decides which specialists to run
        |  (parallel dispatch)
        v
  Recovery | Load | Physio/Biomech | Nutrition | Race Readiness
   Agent      Agent    Agent          Agent        Agent
    |           |         |              |            |
 (Garmin)  (TP+Garmin) (Garmin)     (no feed)      (TP)
    |___________|_________|______________|____________|
                      |
                      v
              Synthesis Step (Supervisor)
              Combines findings into a single
              briefing with visible reasoning
                      |
        ______________|______________
       |                             |
       v                             v
Response to user              Optional: draft note to coach
(readiness briefing)          — requires explicit user approval
                               before being surfaced anywhere
                               (human-in-the-loop)
```

---

## 4. Data Layer — MCP Servers

### 4.1 `trainingpeaks-mcp`
Exposes TrainingPeaks data as tools:
- `get_planned_sessions(date_range)` — prescribed workouts, including structure (intervals, target zones/power)
- `get_completed_sessions(date_range)` — actual executed workouts with metrics
- `get_upcoming_events(horizon_days)` — races/key events marked in TrainingPeaks, with priority (A/B/C race)
- `get_season_plan()` — macro periodization context if available via API

**Engineering considerations:**
- OAuth2 flow with token refresh and secure token storage
- Rate limit handling / backoff
- Normalize TrainingPeaks' workout structure format into a consistent internal schema the agents can reason over

### 4.2 `garmin-mcp`
Exposes Garmin Connect data as tools:
- `get_hrv(date_range)`
- `get_sleep(date_range)`
- `get_resting_hr(date_range)`
- `get_daily_training_load()` / `get_load_balance()` (acute:chronic if exposed)
- `get_activity_details(activity_id)` — pace/power drift, cadence, ground contact time, elevation load

**Engineering considerations:**
- Garmin's API access is less standardized than TrainingPeaks — document whichever approach you use (official Garmin Connect Developer Program, or a well-maintained unofficial client) and be explicit in the README about the tradeoffs
- Handle missing/incomplete data gracefully (e.g., no HRV reading for a day) — agents should reason with uncertainty, not crash

---

## 5. Agent Layer (LangGraph)

### 5.1 Supervisor Agent
**Responsibilities:**
1. Parse the user's query intent (general check-in vs. specific session vs. race readiness)
2. Ground temporal context: today's date, current position in training cycle, nearest upcoming race/key session (via `get_upcoming_events`)
3. Decide which specialist agents are relevant to this query (e.g., a race-readiness question 10 weeks out doesn't need the Race Readiness agent in taper mode; a "how am I feeling generally" query doesn't need Physio agent)
4. Dispatch relevant specialists in parallel (LangGraph parallel branches)
5. Collect specialist outputs and synthesize a single coherent briefing
6. Decide whether a coach-note draft is warranted, and if so, route to the human-in-the-loop interrupt

### 5.2 Recovery Agent
- Tools: `garmin-mcp` (HRV, sleep, resting HR)
- Reasoning: trend analysis over rolling windows (e.g., 7-day vs 28-day HRV baseline), flags suppressed recovery
- Output: recovery status (green/yellow/red) + confidence + supporting data points

### 5.3 Load Agent
- Tools: `trainingpeaks-mcp` (planned + completed), `garmin-mcp` (daily load)
- Reasoning: acute:chronic workload ratio, plan compliance (missed/modified sessions), overreach detection
- Output: current load status, compliance summary, risk flags

### 5.4 Physio/Biomechanics Agent
- Tools: `garmin-mcp` (activity details)
- Reasoning: pace/power drift within sessions, cadence degradation, unusual elevation strain — signals of fatigue-driven form breakdown
- Output: biomechanical flags if any, otherwise "nominal"

### 5.5 Nutrition Agent (heuristic-based, v1)
- No personal data feed — reasons from training load context only
- Tools: consumes Load Agent's output (upcoming session intensity/duration) rather than external data
- Reasoning: general sports-nutrition heuristics scaled to upcoming demand (e.g., carbohydrate loading guidance ahead of a long/high-intensity session, hydration reminders ahead of heat/altitude)
- **Note in the doc/README**: explicitly flagged as heuristic-only, not personalized nutrition advice — important for portfolio honesty and for avoiding scope creep into medical/dietary advice territory
- Marked as extensible: v2 could add a food-logging MCP source (MyFitnessPal/Cronometer) if desired later

### 5.6 Race Readiness Agent
- Tools: `trainingpeaks-mcp` (`get_upcoming_events`, planned/completed sessions)
- Activates only when a race is within a defined horizon (e.g., 21 days)
- Reasoning: taper appropriateness, whether recent load/recovery supports the race priority level (A vs B vs C), consumes outputs from Recovery + Load agents rather than re-deriving them
- Output: race readiness assessment, taper flags

### 5.7 Synthesis (Supervisor, second pass)
- Combines all specialist outputs into one response
- Surfaces the **reasoning chain**, not just a verdict — e.g., "Recovery is flagged yellow because HRV has been below your 28-day baseline for 3 of the last 4 days, and Thursday's plan calls for a threshold session. Load agent shows compliance was high this week, so this isn't an overreach issue — likely accumulated fatigue from the block. Suggest considering a reduced-intensity Thursday."
- Decides whether to offer a coach-note draft

---

## 6. Human-in-the-Loop Design

- The agent **never** writes to TrainingPeaks or contacts the coach directly.
- When warranted, the Supervisor drafts a short note (e.g., "Athlete's HRV has been suppressed for 3 days; consider adjusting Thursday's intensity") and presents it to the user.
- LangGraph `interrupt()` pauses the graph here — execution resumes only after explicit user approval or edit.
- On approval, the note is surfaced as a copyable output (or, as a stretch goal, sent via email/Slack) — but the action always requires the human step.

This demonstrates a realistic enterprise pattern: agents that assist and draft, but don't autonomously take consequential actions.

---

## 7. Tech Stack (original)

- **Orchestration**: LangGraph (Python)
- **API layer**: FastAPI, exposing a chat endpoint and a simple session/query history
- **LLM**: Claude (via Anthropic API) — tool use for MCP calls, structured output for specialist reports
- **MCP servers**: Python, using the official MCP SDK
- **Observability**: LangSmith for full multi-agent trace visualization
- **Storage**: lightweight (SQLite or Postgres) for caching TrainingPeaks/Garmin pulls and storing query history for the eval harness
- **Frontend**: minimal chat UI (can be as simple as a Streamlit app for v1, or a small React/Next.js app if you want a more polished portfolio demo)

---

## 8. Evaluation Plan

Since there's no ground truth for "was this a good recommendation," use **retrospective backtesting**:

1. Select 8-12 historical weeks from your own training history where the outcome is known in hindsight (e.g., a week that preceded an injury, illness, or a notably good/bad race).
2. Run the agent system as if querying on that historical date (feeding it only data available up to that point — no lookahead).
3. Hand-label whether the agent's flags/assessment would have been useful or accurate in hindsight.
4. Track this as a simple scorecard (precision/recall-style: did it flag the weeks that mattered, did it stay quiet on the weeks that were fine).

This is small-scale but shows you think about **agent evaluation**, which is a genuine gap in a lot of portfolio projects.

---

## 9. Build Milestones (original)

1. **MCP servers**: `trainingpeaks-mcp` and `garmin-mcp`, with OAuth working and tools returning normalized data — test independently via MCP inspector before touching LangGraph
2. **Single specialist agent end-to-end**: get the Recovery Agent working standalone against real data, prove the tool-calling loop works
3. **Supervisor + parallel dispatch**: add remaining specialists, get the LangGraph graph routing correctly based on query type
4. **Synthesis + reasoning quality pass**: iterate on prompts so the final briefing is genuinely explanatory, not templated
5. **Human-in-the-loop interrupt**: implement the draft/approve flow
6. **Observability**: wire up LangSmith tracing
7. **Eval harness**: backtest against historical weeks
8. **Minimal UI + deployment**: Streamlit or small Next.js frontend, Dockerized, deployed somewhere demoable (Fly.io/Railway/Render)
9. **Portfolio writeup**: README with architecture diagram, a recorded demo (query → multi-agent trace → answer), and the eval results

---

## 10. Portfolio Presentation Notes

- Lead the README with the architecture diagram and a short GIF/video of a real query being answered — interviewers skim.
- Include a LangSmith trace screenshot showing the parallel specialist dispatch — this is the single most convincing artifact for "this person understands multi-agent systems."
- Be explicit in the README about scope boundaries (nutrition agent is heuristic-only, coach retains full control of the plan) — shows product judgment, not just code.
- Mention the eval methodology even though it's small-scale — most portfolio agent projects skip evaluation entirely, so including any is a differentiator.
