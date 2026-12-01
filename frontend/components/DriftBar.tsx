"use client";

import { motion, useReducedMotion } from "motion/react";

/** Small centered deviation-from-zero bar for a signed percent (pace/HR drift).
 * The fill is visually clamped to +/-CLAMP_PCT so one extreme session can't
 * blow out the bar, but the real number is always shown as text alongside it. */
const CLAMP_PCT = 30;

export function DriftBar({ valuePct, label }: { valuePct: number; label: string }) {
  const shouldReduceMotion = useReducedMotion();
  const clamped = Math.min(CLAMP_PCT, Math.max(-CLAMP_PCT, valuePct));
  const fraction = clamped / CLAMP_PCT; // -1..1

  return (
    <div className="flex flex-col gap-1.5">
      <div className="text-role-caption flex items-center justify-between text-paper-text-muted">
        <span>{label}</span>
        <span className="text-role-number text-paper-text">
          {valuePct > 0 ? "+" : ""}
          {valuePct.toFixed(0)}%
        </span>
      </div>
      <div className="relative h-1.5 rounded-full bg-paper-border">
        <div className="absolute inset-y-0 left-1/2 w-px bg-paper-text-muted/50" aria-hidden />
        <motion.div
          className={`absolute inset-y-0 rounded-full ${fraction >= 0 ? "bg-accent" : "bg-confidence-medium-deep"}`}
          initial={{ width: 0 }}
          animate={{
            width: `${Math.abs(fraction) * 50}%`,
            left: fraction >= 0 ? "50%" : `${50 + fraction * 50}%`,
          }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.6, ease: [0.16, 1, 0.3, 1] }}
        />
      </div>
    </div>
  );
}
