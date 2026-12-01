import type { Briefing, BriefingStateResponse, SpecialistReport } from "./types";

/** Frontend safety net for WRITING_GUIDE.md's punctuation rule (no semicolons,
 * no em/en dashes used as a dash) -- mirrors coach_agent/copy_validation.py's
 * scrub. The backend validator already prevents new violations at generation
 * time; this exists for (a) defense in depth and (b) cleaning up text
 * generated before the backend validator existed, without touching the
 * stored checkpoint data. */
// Abbreviations whose period never actually ends a sentence -- without this,
// "a snack (e.g. fruit + yogurt)" becomes "(e.g. Fruit + yogurt)", which is
// exactly as wrong as the bug this capitalization pass was added to fix.
const SENTENCE_ABBREVIATIONS = /\b(e\.g|i\.e|etc|vs|approx|mr|mrs|ms|dr)$/i;

/** Uppercases the first letter at the very start of the string and right
 * after any sentence-ending [.!?] -- needed because substituting a semicolon
 * for a period (below) creates a new sentence boundary whose next word was
 * never meant to be capitalized (e.g. "...reserve. it's a recovery blip"). */
function capitalizeSentenceStarts(text: string): string {
  return text.replace(/(^\s*|[.!?]\s+)([a-z])/g, (match, lead: string, letter: string, offset: number, full: string) => {
    const beforePeriod = full.slice(0, offset);
    if (SENTENCE_ABBREVIATIONS.test(beforePeriod)) return match;
    return lead + letter.toUpperCase();
  });
}

export function sanitizeText(text: string): string {
  const substituted = text
    .replace(/;\s*/g, ". ")
    .replace(/\s*—\s*/g, ", ")
    .replace(/\s*–\s*/g, "-")
    .trim();
  return capitalizeSentenceStarts(substituted);
}

function sanitizeNullable(text: string | null): string | null {
  return text == null ? text : sanitizeText(text);
}

function sanitizeReport(report: SpecialistReport): SpecialistReport {
  return {
    ...report,
    headline: sanitizeText(report.headline),
    findings: report.findings.map(sanitizeText),
    action: sanitizeNullable(report.action),
    flags: report.flags.map(sanitizeText),
    action_label: sanitizeNullable(report.action_label),
  };
}

function sanitizeBriefing(briefing: Briefing): Briefing {
  return {
    ...briefing,
    verdict: sanitizeNullable(briefing.verdict),
    summary: sanitizeText(briefing.summary),
    recommendation: sanitizeText(briefing.recommendation),
    coach_note_draft: sanitizeNullable(briefing.coach_note_draft),
    specialist_reports: briefing.specialist_reports.map(sanitizeReport),
  };
}

/** Run on every BriefingStateResponse right after it's parsed (both the plain
 * GET fetch and the SSE "done" event) so every component downstream always
 * sees already-clean text, regardless of when it was generated. */
export function sanitizeBriefingResponse(response: BriefingStateResponse): BriefingStateResponse {
  return {
    ...response,
    briefing: response.briefing ? sanitizeBriefing(response.briefing) : null,
    final_note: sanitizeNullable(response.final_note),
  };
}
