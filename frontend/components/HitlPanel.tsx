"use client";

import { useState } from "react";
import { motion } from "motion/react";
import { Button } from "./Button";

type Mode = null | "edit" | "reject";

export function HitlPanel({
  coachNoteDraft,
  busy,
  onApprove,
  onEdit,
  onReject,
}: {
  coachNoteDraft: string;
  busy: boolean;
  onApprove: () => void;
  onEdit: (text: string) => void;
  onReject: (feedback: string) => void;
}) {
  const [mode, setMode] = useState<Mode>(null);
  const [editedText, setEditedText] = useState(coachNoteDraft);
  const [feedback, setFeedback] = useState("");

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
      className="relative overflow-hidden rounded-[18px] paper-card p-6"
    >
      <h3 className="text-role-heading text-sm text-paper-text">
        Note for your coach: review before sending
      </h3>
      <p className="text-role-body mt-1 text-sm text-paper-text-muted">
        Written for your coach, but you both can read it. Nothing is sent without your explicit
        approval below.
      </p>

      <div className="mt-4 rounded-xl border border-paper-border bg-paper-alt p-4 text-[15px] leading-relaxed text-paper-text">
        {mode === "edit" ? (
          <textarea
            value={editedText}
            onChange={(e) => setEditedText(e.target.value)}
            rows={5}
            className="w-full resize-none bg-transparent text-paper-text outline-none"
          />
        ) : (
          coachNoteDraft
        )}
      </div>

      {mode === null && (
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button variant="primary" disabled={busy} onClick={onApprove}>
            Approve
          </Button>
          <Button variant="ghost-paper" disabled={busy} onClick={() => setMode("edit")}>
            Edit
          </Button>
          <Button variant="text-danger" disabled={busy} onClick={() => setMode("reject")}>
            Reject
          </Button>
        </div>
      )}

      {mode === "edit" && (
        <div className="mt-4 flex items-center gap-3">
          <Button variant="primary" disabled={busy} onClick={() => onEdit(editedText)}>
            Send edited version
          </Button>
          <Button variant="ghost-paper" disabled={busy} onClick={() => setMode(null)}>
            Cancel
          </Button>
        </div>
      )}

      {mode === "reject" && (
        <div className="mt-4 space-y-3">
          <input
            type="text"
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            placeholder="What should change? (revises and asks for review again)"
            className="w-full rounded-lg border border-paper-border bg-paper-alt px-3 py-2 text-sm text-paper-text outline-none placeholder:text-paper-text-muted focus:border-accent"
          />
          <div className="flex items-center gap-3">
            <Button variant="ghost-danger" disabled={busy} onClick={() => onReject(feedback)}>
              Reject &amp; revise
            </Button>
            <Button variant="ghost-paper" disabled={busy} onClick={() => setMode(null)}>
              Cancel
            </Button>
          </div>
        </div>
      )}
    </motion.div>
  );
}
