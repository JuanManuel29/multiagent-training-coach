"use client";

import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Briefing, SpecialistReport } from "@/lib/types";
import { ExpandableSection } from "./ExpandableSection";

const SPECIALIST_LABEL: Record<string, string> = {
  recovery: "Recovery",
  load: "Load",
  physio: "Physio",
  nutrition: "Nutrition",
  race_readiness: "Race readiness",
};

const CONFIDENCE_RANK: Record<SpecialistReport["confidence"], number> = {
  low: 0,
  medium: 1,
  high: 2,
};

/** First sentence, stopping at the first [.!?] that's actually a sentence
 * terminator rather than a decimal point -- a naive "stop at the first period"
 * regex breaks on real text like "slept only 5.5 hours", since that period is
 * immediately followed by a digit and a real sentence-ending one never is. */
function firstSentence(text: string): string {
  const match = text.match(/^[\s\S]*?[.!?](?!\d)(?=\s|$)/);
  return (match ? match[0] : text).trim();
}

/** Short label for a chip when a specialist's real `action_label` is missing
 * (only older, pre-migration records) -- never a mid-sentence cut and never a
 * trailing comma. Prefers the first natural clause (comma/period, decimal-safe
 * per firstSentence's rule) with the terminator itself stripped off; falls
 * back to a word-boundary truncation with an ellipsis only when no clause
 * break exists early enough, rather than inventing a separate field. */
function chipText(action: string): string {
  const match = action.match(/^[\s\S]*?[,.](?!\d)(?=\s|$)/);
  const clause = (match ? match[0].slice(0, -1) : action).trim();
  if (clause.length > 0 && clause.length <= 56) return clause;
  const base = clause.length > 0 ? clause : action;
  if (base.length <= 56) return base;
  const truncated = base.slice(0, 53);
  const lastSpace = truncated.lastIndexOf(" ");
  return `${(lastSpace > 20 ? truncated.slice(0, lastSpace) : truncated).trim()}…`;
}

function topActionChips(reports: SpecialistReport[], max = 3) {
  return reports
    .filter((r): r is SpecialistReport & { action: string } => Boolean(r.action))
    .sort((a, b) => CONFIDENCE_RANK[a.confidence] - CONFIDENCE_RANK[b.confidence])
    .slice(0, max);
}

export function BriefingSummaryCard({ briefing }: { briefing: Briefing }) {
  const [expanded, setExpanded] = useState(false);
  const shouldReduceMotion = useReducedMotion();
  const verdict = briefing.verdict || firstSentence(briefing.specialist_reports[0]?.headline ?? briefing.summary);
  const reason = firstSentence(briefing.summary);
  const chips = topActionChips(briefing.specialist_reports);

  return (
    <motion.div
      initial={shouldReduceMotion ? false : { opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: shouldReduceMotion ? 0 : 0.5, ease: [0.16, 1, 0.3, 1] }}
      className="glow-blue relative overflow-hidden rounded-[18px] paper-card p-6 md:p-8"
    >
      <div className="relative z-10">
        <h1 className="text-role-display text-[32px] text-paper-text md:text-[44px]">
          {verdict}
        </h1>
        <p className="text-role-body mt-3 max-w-2xl text-[17px] text-paper-text-muted">{reason}</p>

        {chips.length > 0 && (
          <div className="mt-5 flex flex-wrap gap-2">
            {chips.map((chip) => (
              <span
                key={chip.specialist}
                className="text-role-caption rounded-full border border-paper-border bg-paper-alt px-3 py-1.5 text-paper-text"
              >
                <span className="font-medium">{SPECIALIST_LABEL[chip.specialist]}:</span>{" "}
                {chip.action_label || chipText(chip.action)}
              </span>
            ))}
          </div>
        )}

        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          aria-expanded={expanded}
          className="text-role-label mt-5 normal-case text-paper-text-muted underline-offset-4 hover:text-paper-text hover:underline"
        >
          {expanded ? "Hide full briefing" : "Read full briefing"}
        </button>
        <ExpandableSection expanded={expanded}>
          <div className="mt-4 space-y-4 border-t border-paper-border pt-4">
            <div>
              <h2 className="text-role-label text-paper-text-muted">Summary</h2>
              <p className="text-role-body mt-2 text-[15px] text-paper-text">{briefing.summary}</p>
            </div>
            <div>
              <h2 className="text-role-label text-paper-text-muted">Recommendation</h2>
              <p className="text-role-body mt-2 text-[15px] text-paper-text">
                {briefing.recommendation}
              </p>
            </div>
          </div>
        </ExpandableSection>
      </div>
    </motion.div>
  );
}
