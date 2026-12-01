"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";

/** Smooth height animation for any expand/collapse -- used by the verdict
 * header's full summary/recommendation and the bento tile's Details section.
 * Motion measures "auto" height itself, so no manual ref/ResizeObserver code
 * is needed here. */
export function ExpandableSection({
  expanded,
  children,
}: {
  expanded: boolean;
  children: React.ReactNode;
}) {
  const shouldReduceMotion = useReducedMotion();
  return (
    <AnimatePresence initial={false}>
      {expanded && (
        <motion.div
          key="content"
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: "auto", opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.3, ease: [0.16, 1, 0.3, 1] }}
          className="overflow-hidden"
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
