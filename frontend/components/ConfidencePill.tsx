import type { Confidence } from "@/lib/types";

const FILLED_SEGMENTS: Record<Confidence, number> = { low: 1, medium: 2, high: 3 };
// Base colors read fine against the dark surfaces; the "-deep" variants exist
// because the base confidence hues are only ~1.4-2.3:1 against the new paper
// tone (confirmed by calculation), too pale to register as a filled segment.
const COLOR: Record<Confidence, string> = {
  high: "bg-confidence-high",
  medium: "bg-confidence-medium",
  low: "bg-confidence-low",
};
const COLOR_ON_PAPER: Record<Confidence, string> = {
  high: "bg-confidence-high-deep",
  medium: "bg-confidence-medium-deep",
  low: "bg-confidence-low-deep",
};
const TEXT_LABEL: Record<Confidence, string> = {
  high: "High confidence",
  medium: "Medium confidence",
  low: "Low confidence",
};

/** A subtle 3-step meter replacing the earlier gradient pill -- same confidence
 * tiers, quieter rendering, with a visible text label so the meaning doesn't
 * depend on color alone. Pass onPaper when rendering on a --paper surface. */
export function ConfidencePill({
  confidence,
  onPaper = false,
}: {
  confidence: Confidence;
  onPaper?: boolean;
}) {
  const filled = FILLED_SEGMENTS[confidence];
  const fillColor = onPaper ? COLOR_ON_PAPER[confidence] : COLOR[confidence];
  const trackColor = onPaper ? "bg-paper-border" : "bg-border-hairline";
  const labelColor = onPaper ? "text-paper-text-muted" : "text-text-muted";
  return (
    <div className="flex items-center gap-1.5" title={TEXT_LABEL[confidence]}>
      <span className="flex gap-0.5" aria-hidden>
        {[1, 2, 3].map((segment) => (
          <span
            key={segment}
            className={`h-1.5 w-3 rounded-full ${segment <= filled ? fillColor : trackColor}`}
          />
        ))}
      </span>
      <span className={`text-role-caption ${labelColor}`}>{TEXT_LABEL[confidence]}</span>
    </div>
  );
}
