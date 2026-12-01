// Mirrors backend/app/schemas.py and coach_agent/state.py. Keep in sync by
// hand -- the backend is the source of truth, this is a thin typed reflection
// of it for the frontend.

export type Confidence = "high" | "medium" | "low";

export type SpecialistId =
  | "recovery"
  | "load"
  | "physio"
  | "nutrition"
  | "race_readiness";

export interface SpecialistReport {
  specialist: SpecialistId;
  headline: string;
  confidence: Confidence;
  findings: string[];
  action: string | null;
  action_label: string | null;
  flags: string[];
  raw_data_refs: Record<string, unknown>;
  // Real numeric data already fetched from Garmin, captured programmatically --
  // never invented client-side. null means the metric isn't available this run;
  // render the clean text fallback, never a zero/placeholder value.
  acwr: number | null;
  acute_load: number | null;
  chronic_load: number | null;
  hrv_last_night: number | null;
  hrv_baseline_low: number | null;
  hrv_baseline_high: number | null;
  pace_drift_pct: number | null;
  hr_drift_pct: number | null;
}

export interface Briefing {
  summary: string;
  specialist_reports: SpecialistReport[];
  recommendation: string;
  coach_note_draft: string | null;
  verdict: string | null;
}

export type BriefingStatus = "empty" | "pending_review" | "complete";
export type HumanDecision = "approved" | "edited" | "rejected";

export interface BriefingStateResponse {
  thread_id: string;
  date: string;
  status: BriefingStatus;
  briefing: Briefing | null;
  final_note: string | null;
  human_decision: HumanDecision | null;
}

export interface ResumeRequest {
  action: HumanDecision;
  edited_text?: string;
  feedback?: string;
}

// Real per-agent SSE events from backend/app/service.py's stream_mode="tasks"
// bridge -- never a timer. `node` is the graph node name (e.g. "recovery",
// "synthesis"); `label` is coach-voice status copy for that moment.
export interface AgentProgressEvent {
  node: string;
  label: string;
}

export interface AgentErrorEvent {
  node: string;
  message: string;
}
