"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { getBriefing, resumeBriefing, runBriefing } from "@/lib/api";
import type { AgentErrorEvent, AgentProgressEvent, BriefingStateResponse, SpecialistId, SpecialistReport } from "@/lib/types";
import { BriefingSummaryCard } from "@/components/BriefingSummaryCard";
import { SpecialistReportCard } from "@/components/SpecialistReportCard";
import { HitlPanel } from "@/components/HitlPanel";
import { AgentProgressGrid, type AgentProgressState, type AgentStatus } from "@/components/AgentProgressGrid";
import { Button } from "@/components/Button";
import { WaveformMark } from "@/components/WaveformMark";
import { useRegisterDateHeader } from "@/components/AppShell";

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

const SPECIALIST_DISPLAY_NAME: Record<SpecialistId, string> = {
  recovery: "Recovery",
  load: "Load",
  physio: "Physio",
  nutrition: "Nutrition",
  race_readiness: "Race readiness",
};

const ALWAYS_DISPATCHED: SpecialistId[] = ["recovery", "load", "physio", "nutrition"];

function initialAgentStates(): AgentProgressState[] {
  return [
    ...ALWAYS_DISPATCHED.map((id) => ({
      id,
      displayName: SPECIALIST_DISPLAY_NAME[id],
      status: "waiting" as AgentStatus,
      label: `Waiting to check ${SPECIALIST_DISPLAY_NAME[id].toLowerCase()}`,
    })),
    { id: "synthesis" as const, displayName: "Recommendation", status: "waiting" as AgentStatus, label: "Waiting to build your recommendation" },
  ];
}

const CONFIDENCE_RANK: Record<SpecialistReport["confidence"], number> = { low: 0, medium: 1, high: 2 };

function primarySpecialist(reports: SpecialistReport[]): string | null {
  const withAction = reports.filter((r) => r.action);
  if (withAction.length === 0) return reports[0]?.specialist ?? null;
  return [...withAction].sort((a, b) => CONFIDENCE_RANK[a.confidence] - CONFIDENCE_RANK[b.confidence])[0]
    .specialist;
}

export default function CoachAppPage() {
  // `date` starts null (rather than reading the current date at render time)
  // so the client bundle has no dynamic server/prerender-time value -- the
  // real "today" is only read once mounted, in the effect below.
  const [date, setDate] = useState<string | null>(null);
  const [state, setState] = useState<BriefingStateResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [agentStates, setAgentStates] = useState<AgentProgressState[]>(initialAgentStates());
  const [error, setError] = useState<string | null>(null);

  const loadState = useCallback(async (d: string) => {
    setLoading(true);
    setError(null);
    try {
      setState(await getBriefing(d));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load briefing.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (date === null) {
      // The real "today" only exists once mounted in the browser -- there's
      // no way to derive it from props/state, so a one-time setState here
      // (rather than a lazy useState initializer, which would also run
      // during server prerendering) is the correct escape hatch.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setDate(todayIso());
      return;
    }
    loadState(date);
  }, [date, loadState]);

  useRegisterDateHeader(date === null ? null : { date, maxDate: todayIso(), onChange: setDate });

  if (date === null) {
    return (
      <div className="min-h-screen bg-canvas-gradient">
        <div className="mx-auto max-w-[1200px] px-6 py-10">
          <div className="h-24 animate-pulse rounded-2xl border border-border-hairline bg-surface" />
        </div>
      </div>
    );
  }

  const currentDate = date;

  function handleAgentStarted(e: AgentProgressEvent) {
    setAgentStates((prev) => {
      const exists = prev.some((a) => a.id === e.node);
      const updated = exists
        ? prev.map((a) => (a.id === e.node ? { ...a, status: "working" as AgentStatus, label: e.label } : a))
        : // race_readiness only ever shows up here if the supervisor actually dispatched it
          [
            ...prev.slice(0, -1),
            {
              id: e.node as SpecialistId,
              displayName: SPECIALIST_DISPLAY_NAME[e.node as SpecialistId] ?? e.node,
              status: "working" as AgentStatus,
              label: e.label,
            },
            prev[prev.length - 1],
          ];
      return updated;
    });
  }

  function handleAgentFinished(e: AgentProgressEvent) {
    setAgentStates((prev) =>
      prev.map((a) => (a.id === e.node ? { ...a, status: "done" as AgentStatus, label: e.label } : a))
    );
  }

  function handleAgentError(e: AgentErrorEvent) {
    setAgentStates((prev) =>
      prev.map((a) => (a.id === e.node ? { ...a, status: "error" as AgentStatus, label: e.message } : a))
    );
  }

  async function handleRun() {
    setBusy(true);
    setAgentStates(initialAgentStates());
    setError(null);
    await runBriefing(currentDate, {
      onAgentStarted: handleAgentStarted,
      onAgentFinished: handleAgentFinished,
      onAgentError: handleAgentError,
      onDone: (s) => setState(s),
      onError: (msg) => setError(msg),
    });
    setBusy(false);
  }

  async function handleResume(action: "approved" | "edited" | "rejected", extra?: string) {
    setBusy(true);
    setAgentStates(initialAgentStates());
    setError(null);
    const body =
      action === "edited"
        ? { action, edited_text: extra ?? "" }
        : action === "rejected"
          ? { action, feedback: extra ?? "" }
          : { action };
    await resumeBriefing(currentDate, body, {
      onAgentStarted: handleAgentStarted,
      onAgentFinished: handleAgentFinished,
      onAgentError: handleAgentError,
      onDone: (s) => setState(s),
      onError: (msg) => setError(msg),
    });
    setBusy(false);
  }

  const isToday = date === todayIso();

  function renderBentoGrid(reports: SpecialistReport[]) {
    const primary = primarySpecialist(reports);
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {reports.map((report, i) => (
          <SpecialistReportCard
            key={report.specialist}
            report={report}
            index={i}
            large={report.specialist === primary}
          />
        ))}
      </div>
    );
  }

  return (
    <div className="relative min-h-screen bg-canvas-gradient">
      <main className="mx-auto max-w-[1200px] px-6 py-10">
        {error && (
          <div className="mb-6 rounded-xl border border-confidence-low/30 bg-confidence-low/10 px-4 py-3 text-sm text-confidence-low">
            {error}
          </div>
        )}

        {loading ? (
          <div className="h-24 animate-pulse rounded-2xl border border-border-hairline bg-surface" />
        ) : state?.final_note ? (
          <div className="space-y-6">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="paper-card rounded-[18px] p-6"
            >
              <p className="text-xs font-medium tracking-wide text-paper-text-muted uppercase">
                {state.human_decision === "approved"
                  ? "Approved"
                  : state.human_decision === "edited"
                    ? "Approved (edited)"
                    : "Sent"}
                : this is what would go to your coach
              </p>
              <p className="mt-2 text-[15px] leading-relaxed text-paper-text">
                {state.final_note}
              </p>
            </motion.div>
            {state.briefing && (
              <>
                <BriefingSummaryCard briefing={state.briefing} />
                {renderBentoGrid(state.briefing.specialist_reports)}
              </>
            )}
          </div>
        ) : state?.status === "pending_review" && state.briefing ? (
          <div className="space-y-6">
            <BriefingSummaryCard briefing={state.briefing} />
            {renderBentoGrid(state.briefing.specialist_reports)}
            <HitlPanel
              coachNoteDraft={state.briefing.coach_note_draft ?? ""}
              busy={busy}
              onApprove={() => handleResume("approved")}
              onEdit={(text) => handleResume("edited", text)}
              onReject={(feedback) => handleResume("rejected", feedback)}
            />
            {busy && <AgentProgressGrid agents={agentStates} />}
          </div>
        ) : state?.briefing ? (
          <div className="space-y-6">
            <BriefingSummaryCard briefing={state.briefing} />
            {renderBentoGrid(state.briefing.specialist_reports)}
          </div>
        ) : isToday ? (
          <div className="flex min-h-[60vh] flex-col items-center justify-center">
            <div className="glow-blue relative flex w-full max-w-md flex-col items-center gap-5 rounded-[18px] border border-border-hairline bg-surface px-10 py-12 text-center">
              <WaveformMark />
              <div className="space-y-1.5">
                <p className="text-[15px] font-medium text-text-primary">
                  No briefing yet for today.
                </p>
                <p className="text-sm text-text-muted">
                  Running it reads this morning&apos;s data and takes under two minutes.
                </p>
              </div>
              <Button variant="primary" disabled={busy} onClick={handleRun}>
                {busy ? "Running…" : "Run today's briefing"}
              </Button>
              {busy && (
                <div className="w-full">
                  <AgentProgressGrid agents={agentStates} />
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex min-h-[60vh] flex-col items-center justify-center">
            <div className="flex w-full max-w-md flex-col items-center gap-4 rounded-[18px] border border-border-hairline bg-surface px-10 py-12 text-center">
              <WaveformMark muted />
              <p className="text-sm text-text-muted">
                No briefing was run on this date. Only today&apos;s briefing can be run live.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
