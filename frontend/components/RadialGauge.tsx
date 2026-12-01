"use client";

import { motion, useReducedMotion } from "motion/react";

/** A 270-degree radial gauge for one real bounded metric (ACWR, HRV-vs-baseline).
 * Never pass an estimated/invented value -- callers already only render this
 * when the underlying field is non-null; see SpecialistReportCard.tsx. */
export function RadialGauge({
  value,
  min,
  max,
  optimalLow,
  optimalHigh,
  displayValue,
  caption,
}: {
  value: number;
  min: number;
  max: number;
  optimalLow?: number;
  optimalHigh?: number;
  displayValue: string;
  caption: string;
}) {
  const shouldReduceMotion = useReducedMotion();
  const size = 112;
  const stroke = 10;
  const radius = (size - stroke) / 2;
  const sweep = 270;
  const circumference = (sweep / 360) * 2 * Math.PI * radius;

  const clamp = (v: number) => Math.min(1, Math.max(0, v));
  const toOffset = (fraction: number) => circumference * (1 - clamp(fraction));

  const fraction = clamp((value - min) / (max - min));
  const targetOffset = toOffset(fraction);

  const optimalArc =
    optimalLow !== undefined && optimalHigh !== undefined
      ? {
          startFraction: clamp((optimalLow - min) / (max - min)),
          endFraction: clamp((optimalHigh - min) / (max - min)),
        }
      : null;

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative" style={{ width: size, height: size }}>
        <svg
          width={size}
          height={size}
          viewBox={`0 0 ${size} ${size}`}
          className="-rotate-[225deg]"
        >
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--paper-border)"
            strokeWidth={stroke}
            strokeDasharray={`${circumference} ${2 * Math.PI * radius}`}
            strokeLinecap="round"
          />
          {optimalArc && (
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="var(--confidence-high-deep)"
              strokeOpacity={0.25}
              strokeWidth={stroke}
              strokeDasharray={`${circumference * (optimalArc.endFraction - optimalArc.startFraction)} ${2 * Math.PI * radius}`}
              strokeDashoffset={-circumference * optimalArc.startFraction}
              strokeLinecap="round"
            />
          )}
          <motion.circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={stroke}
            strokeDasharray={`${circumference} ${2 * Math.PI * radius}`}
            strokeLinecap="round"
            initial={{ strokeDashoffset: shouldReduceMotion ? targetOffset : circumference }}
            animate={{ strokeDashoffset: targetOffset }}
            transition={{ duration: shouldReduceMotion ? 0 : 0.8, ease: [0.16, 1, 0.3, 1] }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-role-number text-lg font-semibold text-paper-text">
            {displayValue}
          </span>
        </div>
      </div>
      <p className="text-role-caption text-paper-text-muted">{caption}</p>
    </div>
  );
}
