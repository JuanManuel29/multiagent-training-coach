const BAR_HEIGHTS = [6, 14, 9, 20, 12, 24, 10, 16, 7];

export function WaveformMark({ muted = false }: { muted?: boolean }) {
  return (
    <svg
      width="108"
      height="24"
      viewBox="0 0 108 24"
      fill="none"
      aria-hidden="true"
      className={muted ? "text-text-muted/40" : "text-accent"}
    >
      {BAR_HEIGHTS.map((h, i) => (
        <rect
          key={i}
          x={i * 12}
          y={(24 - h) / 2}
          width="4"
          rx="2"
          height={h}
          fill="currentColor"
          opacity={muted ? 0.6 : 0.3 + (h / 24) * 0.7}
        />
      ))}
    </svg>
  );
}
