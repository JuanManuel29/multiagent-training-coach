"use client";

import type { MouseEvent as ReactMouseEvent } from "react";
import Link from "next/link";
import { motion, useReducedMotion, type Variants } from "motion/react";
import { Button } from "@/components/Button";

const SPECIALISTS = [
  {
    name: "Recovery",
    copy: "Reads HRV, sleep, resting heart rate, and Body Battery together, so one good night doesn't hide three tired ones.",
  },
  {
    name: "Load",
    copy: "Tracks acute:chronic workload ratio against what your coach actually prescribed, not just what you logged.",
  },
  {
    name: "Physio",
    copy: "Watches for fatigue-driven form changes before they turn into the kind of thing that ends a training block.",
  },
  {
    name: "Nutrition",
    copy: "Scales fueling guidance to the week ahead, grounded in what Recovery and Load are seeing right now.",
  },
  {
    name: "Race readiness",
    copy: "Only shows up when a race is close enough to matter, and reasons about taper, not just fitness.",
  },
];

const TRUST_STEPS = ["Draft", "You review", "You approve", "Sent"];

const heroContainer: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.12 } },
};

const heroItem: Variants = {
  hidden: { opacity: 0, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: [0.16, 1, 0.3, 1] } },
};

/** Moves the cursor-following border/halo for .landing-card-glow cards -- same
 * --spot-x/--spot-y CSS-variable pattern as .tile-spotlight in
 * SpecialistReportCard.tsx, just using currentTarget directly since these
 * cards don't otherwise need a ref. */
function handleCardSpotlight(e: ReactMouseEvent<HTMLDivElement>) {
  const el = e.currentTarget;
  const rect = el.getBoundingClientRect();
  el.style.setProperty("--spot-x", `${e.clientX - rect.left}px`);
  el.style.setProperty("--spot-y", `${e.clientY - rect.top}px`);
}

export default function LandingPage() {
  const shouldReduceMotion = useReducedMotion();

  return (
    <div className="relative min-h-screen overflow-hidden bg-canvas-gradient">
      <div className="glow-blue glow-ember relative">
        <motion.section
          variants={shouldReduceMotion ? undefined : heroContainer}
          initial={shouldReduceMotion ? false : "hidden"}
          animate={shouldReduceMotion ? undefined : "show"}
          className="relative z-10 mx-auto flex max-w-[1200px] flex-col items-center px-6 pt-20 pb-28 text-center"
        >
          <motion.h1
            variants={shouldReduceMotion ? undefined : heroItem}
            className="text-accent-gradient max-w-3xl text-5xl font-bold tracking-tight sm:text-[68px] sm:leading-[1.05]"
          >
            A second set of eyes on your training.
          </motion.h1>
          <motion.p
            variants={shouldReduceMotion ? undefined : heroItem}
            className="mt-6 max-w-xl text-lg leading-relaxed text-text-secondary"
          >
            Five specialist agents reason over what your coach prescribed, what you actually did,
            and how your body is holding up, then draft a note for your coach, grounded in real
            sports-science evidence. You approve everything before it goes anywhere.
          </motion.p>
          <motion.div variants={shouldReduceMotion ? undefined : heroItem} className="mt-8">
            <Link href="/app">
              <Button variant="primary" className="px-6 py-3 text-base">
                Run today&apos;s briefing
              </Button>
            </Link>
          </motion.div>

          <motion.div
            variants={shouldReduceMotion ? undefined : heroItem}
            onMouseMove={shouldReduceMotion ? undefined : handleCardSpotlight}
            className="landing-card-glow paper-card mt-16 w-full max-w-3xl rounded-[18px] p-6 text-left"
          >
            <p className="text-role-label text-paper-text-muted">
              Today&apos;s note to your coach
            </p>
            <p className="text-role-body mt-2 text-[15px] text-paper-text">
              Compliance has been solid this week, but Thursday&apos;s threshold session landed on
              top of two short nights. Recovery time is the binding constraint, not fitness.
              I&apos;d move tomorrow&apos;s intervals to Saturday and keep Friday easy.
            </p>
          </motion.div>
        </motion.section>
      </div>

      <section className="relative z-10 mx-auto max-w-[1200px] px-6 py-20">
        <motion.h2
          initial={shouldReduceMotion ? false : { opacity: 0, y: 12 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.5 }}
          className="text-role-label text-center text-text-muted"
        >
          Five specialists, one briefing
        </motion.h2>
        <div className="mt-6 flex flex-wrap justify-center gap-4">
          {SPECIALISTS.map((s, i) => (
            <motion.div
              key={s.name}
              initial={shouldReduceMotion ? false : { opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{
                duration: shouldReduceMotion ? 0 : 0.5,
                delay: shouldReduceMotion ? 0 : i * 0.08,
                ease: [0.16, 1, 0.3, 1],
              }}
              onMouseMove={shouldReduceMotion ? undefined : handleCardSpotlight}
              whileHover={shouldReduceMotion ? undefined : { y: -3 }}
              className="landing-card-glow paper-card w-full max-w-[360px] rounded-2xl p-5 text-center sm:w-[300px]"
            >
              <h3 className="text-role-heading text-sm text-paper-text">{s.name}</h3>
              <p className="text-role-body mt-2 text-sm text-paper-text-muted">{s.copy}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="relative z-10 mx-auto max-w-[1200px] px-6 pb-24">
        <motion.div
          initial={shouldReduceMotion ? false : { opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.5, ease: [0.16, 1, 0.3, 1] }}
          onMouseMove={shouldReduceMotion ? undefined : handleCardSpotlight}
          className="landing-card-glow paper-card rounded-[18px] p-8 text-center"
        >
          <p className="text-role-label text-paper-text-muted">You stay in control</p>
          <h2 className="text-role-heading mt-2 text-2xl text-paper-text">
            Nothing reaches your coach without your approval.
          </h2>
          <p className="text-role-body mx-auto mt-3 max-w-xl text-sm text-paper-text-muted">
            Every briefing ends as a draft. You read it, edit it, or send it back for a revision.
            Only when you approve does anything go to your coach.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
            {TRUST_STEPS.map((step, i) => (
              <span key={step} className="flex items-center gap-2">
                <span className="text-role-caption rounded-full border border-paper-border bg-paper-alt px-3 py-1 text-paper-text-muted">
                  {step}
                </span>
                {i < TRUST_STEPS.length - 1 && (
                  <span aria-hidden className="text-paper-text-muted">
                    &rarr;
                  </span>
                )}
              </span>
            ))}
          </div>

          <div className="mt-6">
            <Link href="/app">
              <Button variant="primary">Open the app</Button>
            </Link>
          </div>
        </motion.div>
      </section>
    </div>
  );
}
