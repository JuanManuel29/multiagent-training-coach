"use client";

import { useRef, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { SpecialistReport } from "@/lib/types";
import { ConfidencePill } from "./ConfidencePill";
import { RadialGauge } from "./RadialGauge";
import { DriftBar } from "./DriftBar";
import { ExpandableSection } from "./ExpandableSection";

const SPECIALIST_LABEL: Record<SpecialistReport["specialist"], string> = {
  recovery: "Recovery",
  load: "Load",
  physio: "Physio",
  nutrition: "Nutrition",
  race_readiness: "Race readiness",
};

/** The one signature visual per tile, built only from real fields the backend
 * already populates (coach_agent/state.py) -- never a derived/invented number.
 * Returns null (clean text treatment, nothing else rendered) when the
 * specialist's field wasn't available this run. */
function SignatureVisual({ report }: { report: SpecialistReport }) {
  if (report.specialist === "load" && report.acwr != null) {
    return (
      <RadialGauge
        value={report.acwr}
        min={0}
        max={2}
        optimalLow={0.8}
        optimalHigh={1.3}
        displayValue={report.acwr.toFixed(2)}
        caption="Acute:chronic workload ratio"
      />
    );
  }
  if (
    report.specialist === "recovery" &&
    report.hrv_last_night != null &&
    report.hrv_baseline_low != null &&
    report.hrv_baseline_high != null
  ) {
    return (
      <RadialGauge
        value={report.hrv_last_night}
        min={report.hrv_baseline_low - 15}
        max={report.hrv_baseline_high + 15}
        optimalLow={report.hrv_baseline_low}
        optimalHigh={report.hrv_baseline_high}
        displayValue={String(report.hrv_last_night)}
        caption="HRV vs. your baseline"
      />
    );
  }
  if (
    report.specialist === "physio" &&
    (report.pace_drift_pct != null || report.hr_drift_pct != null)
  ) {
    return (
      <div className="w-full max-w-[220px] space-y-3">
        {report.pace_drift_pct != null && (
          <DriftBar valuePct={report.pace_drift_pct} label="Pace drift" />
        )}
        {report.hr_drift_pct != null && <DriftBar valuePct={report.hr_drift_pct} label="HR drift" />}
      </div>
    );
  }
  return null;
}

export function SpecialistReportCard({
  report,
  index,
  large = false,
}: {
  report: SpecialistReport;
  index: number;
  large?: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const hasDetails = report.findings.length > 0 || report.flags.length > 0;
  const shouldReduceMotion = useReducedMotion();
  const cardRef = useRef<HTMLDivElement>(null);

  function handleMouseMove(e: React.MouseEvent<HTMLDivElement>) {
    if (shouldReduceMotion || !cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    cardRef.current.style.setProperty("--spot-x", `${e.clientX - rect.left}px`);
    cardRef.current.style.setProperty("--spot-y", `${e.clientY - rect.top}px`);
  }

  return (
    <motion.div
      ref={cardRef}
      onMouseMove={handleMouseMove}
      initial={shouldReduceMotion ? false : { opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{
        duration: shouldReduceMotion ? 0 : 0.4,
        delay: shouldReduceMotion ? 0 : index * 0.06,
        ease: [0.16, 1, 0.3, 1],
      }}
      whileHover={shouldReduceMotion ? undefined : { y: -3 }}
      className={`tile-spotlight group relative overflow-hidden rounded-2xl paper-card p-5 transition-shadow duration-200 hover:shadow-[0_12px_32px_rgba(20,15,8,0.28)] ${
        large ? "md:col-span-2" : ""
      }`}
    >
      <div className="relative z-10">
        <div className="flex items-start justify-between gap-3">
          <h3
            className={`text-role-heading text-paper-text ${large ? "text-base" : "text-sm"}`}
          >
            {SPECIALIST_LABEL[report.specialist]}
          </h3>
          <ConfidencePill confidence={report.confidence} onPaper />
        </div>

        <div className={`mt-4 flex gap-5 ${large ? "flex-row items-start" : "flex-col"}`}>
          <SignatureVisual report={report} />
          <p className="text-role-body flex-1 text-[15px] text-paper-text-muted">
            {report.headline}
          </p>
        </div>

        {report.action && (
          <div className="mt-4 rounded-xl bg-accent/10 px-4 py-3">
            <p className="text-role-label text-accent-deep">Do this</p>
            <p className="text-role-body mt-1 text-sm text-paper-text">{report.action}</p>
          </div>
        )}

        {hasDetails && (
          <div className="mt-3">
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              aria-expanded={expanded}
              className="text-role-label normal-case text-paper-text-muted hover:text-paper-text"
            >
              {expanded ? "Hide details" : "Details"}
            </button>
            <ExpandableSection expanded={expanded}>
              <div className="mt-2 space-y-2">
                {report.findings.length > 0 && (
                  <ul className="text-role-body list-disc space-y-1 pl-4 text-sm text-paper-text-muted">
                    {report.findings.map((finding, i) => (
                      <li key={i}>{finding}</li>
                    ))}
                  </ul>
                )}
                {report.flags.map((flag, i) => (
                  <p
                    key={i}
                    className="text-role-body rounded-lg border border-confidence-low-deep/25 bg-confidence-low-deep/10 px-3 py-2 text-sm text-confidence-low-deep"
                  >
                    {flag}
                  </p>
                ))}
              </div>
            </ExpandableSection>
          </div>
        )}
      </div>
    </motion.div>
  );
}
