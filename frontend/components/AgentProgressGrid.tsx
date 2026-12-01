"use client";

import { motion } from "motion/react";
import type { SpecialistId } from "@/lib/types";

export type AgentStatus = "waiting" | "working" | "done" | "error";

export interface AgentProgressState {
  id: SpecialistId | "synthesis";
  displayName: string;
  status: AgentStatus;
  label: string;
}

const DOT_CLASS: Record<AgentStatus, string> = {
  waiting: "bg-text-muted/40",
  working: "bg-accent",
  done: "bg-confidence-high",
  error: "bg-confidence-low",
};

function StatusDot({ status }: { status: AgentStatus }) {
  if (status === "working") {
    return (
      <span className="relative flex h-2 w-2" aria-hidden>
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent opacity-60 motion-reduce:animate-none" />
        <span className="relative inline-flex h-2 w-2 rounded-full bg-accent" />
      </span>
    );
  }
  return <span className={`h-2 w-2 rounded-full ${DOT_CLASS[status]}`} aria-hidden />;
}

/** One row per specialist plus a final synthesis row, driven entirely by real
 * agent_started/agent_finished/agent_error SSE events -- see lib/api.ts and
 * app/app/page.tsx. aria-live announces each status change for screen readers
 * without re-announcing the whole list every tick. */
export function AgentProgressGrid({ agents }: { agents: AgentProgressState[] }) {
  return (
    <div
      className="rounded-[18px] border border-border-hairline bg-surface p-5"
      aria-live="polite"
    >
      <ul className="space-y-3">
        {agents.map((agent) => (
          <motion.li
            key={agent.id}
            layout
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: agent.status === "waiting" ? 0.5 : 1, x: 0 }}
            transition={{ duration: 0.25 }}
            className="flex items-center gap-3 text-sm"
          >
            <StatusDot status={agent.status} />
            <span className={agent.status === "waiting" ? "text-text-muted" : "text-text-secondary"}>
              {agent.label}
            </span>
          </motion.li>
        ))}
      </ul>
    </div>
  );
}
