"use client";

import { createContext, useContext, useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, useReducedMotion } from "motion/react";
import { Button } from "./Button";
import { DatePickerPopover } from "./DatePickerPopover";

/** BrandMark: a simple upward chevron in the accent gradient -- progress and
 * momentum, not a literal sports pictogram. Paired with the wordmark in
 * Geist Sans (same family as the rest of the UI, not a new one). */
function BrandMark() {
  return (
    <svg width="22" height="22" viewBox="0 0 26 26" fill="none" aria-hidden>
      <path
        d="M4 17L11 9L16 14L22 7"
        stroke="url(#brandMarkGradient)"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="22" cy="7" r="2.2" fill="var(--accent)" />
      <defs>
        <linearGradient id="brandMarkGradient" x1="4" y1="17" x2="22" y2="7">
          <stop stopColor="var(--accent)" />
          <stop offset="1" stopColor="#8f6cf0" />
        </linearGradient>
      </defs>
    </svg>
  );
}

interface DateHeaderInfo {
  date: string;
  maxDate: string;
  onChange: (iso: string) => void;
}

const DateHeaderContext = createContext<{
  info: DateHeaderInfo | null;
  setInfo: (info: DateHeaderInfo | null) => void;
} | null>(null);

/** Lets the /app page (rendered below AppShell in the tree) register its date
 * state so the persistent header can show/control it -- the header lives
 * above the page in the component tree, so this is the one place a page
 * needs to hand data up into the shared shell. Registers in an effect (never
 * during render -- calling a parent's setState while a child renders is
 * unsafe in React) and clears on unmount so leaving /app reverts the header. */
export function useRegisterDateHeader(info: DateHeaderInfo | null) {
  const ctx = useContext(DateHeaderContext);
  if (!ctx) throw new Error("useRegisterDateHeader must be used within AppShell");
  const { setInfo } = ctx;
  useEffect(() => {
    setInfo(info);
    return () => setInfo(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [info?.date, info?.maxDate, info?.onChange]);
}

function formatDateHeading(iso: string): { heading: string; caption: string } {
  const target = new Date(`${iso}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const diffDays = Math.round((target.getTime() - today.getTime()) / 86_400_000);

  const heading = target.toLocaleDateString(undefined, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });

  const caption =
    diffDays === 0
      ? "Today"
      : diffDays === -1
        ? "Yesterday"
        : diffDays === 1
          ? "Tomorrow"
          : diffDays < 0
            ? `${Math.abs(diffDays)} days ago`
            : `In ${diffDays} days`;

  return { heading, caption };
}

function HeaderRightSlot() {
  const pathname = usePathname();
  const ctx = useContext(DateHeaderContext);
  const info = ctx?.info ?? null;

  if (pathname === "/app" && info) {
    const { heading, caption } = formatDateHeading(info.date);
    return (
      <DatePickerPopover
        date={info.date}
        maxDate={info.maxDate}
        onChange={info.onChange}
        trigger={
          <button
            type="button"
            className="group flex flex-col items-end rounded-lg px-2 py-1 text-right hover:bg-surface-elevated"
          >
            <span className="text-role-heading text-sm text-text-primary">{heading}</span>
            <span className="text-role-caption text-text-muted">{caption}</span>
          </button>
        }
      />
    );
  }

  return (
    <Link href="/app">
      <Button variant="ghost">Open the app</Button>
    </Link>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const shouldReduceMotion = useReducedMotion();
  const [info, setInfoState] = useState<DateHeaderInfo | null>(null);
  const setInfo = useCallback((next: DateHeaderInfo | null) => setInfoState(next), []);

  return (
    <DateHeaderContext.Provider value={{ info, setInfo }}>
      <div className="flex min-h-full flex-col">
        <motion.header
          initial={shouldReduceMotion ? false : { opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.4, ease: "easeOut" }}
          className="sticky top-0 isolate z-10 border-b border-border-hairline bg-canvas/95 backdrop-blur-md"
        >
          <div className="mx-auto flex max-w-[1200px] items-center justify-between px-6 py-4">
            <Link href="/" className="flex items-center gap-2.5">
              <BrandMark />
              <span className="text-role-heading text-[15px] text-text-primary">
                Coach&apos;s Assistant
              </span>
            </Link>
            <HeaderRightSlot />
          </div>
        </motion.header>
        {/* The page-transition animation itself lives in app/template.tsx, not
            here. A persistent-layout AnimatePresence keyed off usePathname()
            looked right but had a real, reproducible bug (confirmed in a
            production build, not just dev): Next.js can commit the new
            page's `children` one render ahead of `usePathname()` catching up,
            so the new content would snap in under the *old* key with no
            animation, then the key update a tick later replayed the
            exit/enter cycle on content that was already showing -- a visible
            double-flash. template.tsx remounts in atomic sync with the real
            route content (that's what it's for), which sidesteps the
            desync entirely. */}
        <main className="relative z-0 flex-1">{children}</main>
      </div>
    </DateHeaderContext.Provider>
  );
}
