"use client";

import { motion, useReducedMotion } from "motion/react";

/** Next.js remounts a template on every navigation (unlike layout.tsx, which
 * persists -- see components/AppShell.tsx for why that distinction is exactly
 * what fixed a real double-flash bug here). That remount is itself the
 * "replay on every page" mechanism, so this only needs a plain enter
 * animation, no AnimatePresence/exit choreography: a soft fade + small rise,
 * no slide/scale/flash. */
export default function Template({ children }: { children: React.ReactNode }) {
  const shouldReduceMotion = useReducedMotion();
  return (
    <motion.div
      initial={shouldReduceMotion ? false : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: shouldReduceMotion ? 0 : 0.3, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  );
}
