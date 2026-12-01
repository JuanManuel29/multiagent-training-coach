"use client";

import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "ghost" | "ghost-paper" | "ghost-danger" | "text-danger";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full text-sm font-medium px-5 py-2.5 transition-colors duration-200 disabled:opacity-40 disabled:cursor-not-allowed";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-accent text-white hover:bg-accent-hover",
  ghost:
    "bg-transparent text-text-primary border border-border-hairline hover:border-text-secondary",
  "ghost-paper":
    "bg-transparent text-paper-text border border-paper-border hover:border-paper-text-muted",
  // Reject is deliberately never a filled/destructive button -- rejecting a
  // coach-note draft is a request to revise, not a delete (see DESIGN.md).
  "ghost-danger":
    "bg-transparent text-confidence-low border border-confidence-low/30 hover:border-confidence-low/60",
  "text-danger": "bg-transparent text-confidence-low px-2 py-1 underline-offset-4 hover:underline",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button className={`${BASE} ${VARIANTS[variant]} ${className}`} {...props} />;
}
