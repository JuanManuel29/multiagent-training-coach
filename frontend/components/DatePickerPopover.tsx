"use client";

import { useState } from "react";
import * as Popover from "@radix-ui/react-popover";
import { DayPicker } from "react-day-picker";
import { motion, useReducedMotion } from "motion/react";
import "react-day-picker/style.css";

/** Custom date picker: Radix Popover gives the trigger/overlay (positioning,
 * focus trap, outside-click and Escape dismissal, keyboard support) for free;
 * react-day-picker renders the calendar grid, themed to the app's tokens via
 * its CSS custom properties (see .date-picker-popover in globals.css) rather
 * than the library's default look. */
export function DatePickerPopover({
  date,
  maxDate,
  onChange,
  trigger,
}: {
  date: string;
  maxDate: string;
  onChange: (iso: string) => void;
  trigger: React.ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const shouldReduceMotion = useReducedMotion();

  const selected = new Date(`${date}T00:00:00`);
  const disabledAfter = new Date(`${maxDate}T00:00:00`);

  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger asChild>{trigger}</Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          align="end"
          sideOffset={8}
          className="date-picker-popover z-20 rounded-2xl border border-paper-border bg-paper p-3 shadow-[0_8px_24px_rgba(20,15,8,0.22)]"
        >
          <motion.div
            initial={shouldReduceMotion ? false : { opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: shouldReduceMotion ? 0 : 0.15, ease: "easeOut" }}
          >
            <DayPicker
              mode="single"
              selected={selected}
              defaultMonth={selected}
              disabled={{ after: disabledAfter }}
              onSelect={(day) => {
                if (!day) return;
                const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`;
                onChange(iso);
                setOpen(false);
              }}
            />
          </motion.div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
