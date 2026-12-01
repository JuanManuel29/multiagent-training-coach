# DESIGN.md — Coach's Assistant, selected direction

**Status: SELECTED.** Synthesized from `design-research.md` (Strava, Eight Sleep, Fey, TWOTWO — plus Frame.io's layered-gradient canvas and Ciridae's ember-pulse accent for this revision). Dark-first, but built from tonal depth and gradients rather than a flat near-black, with deliberate light "paper" surfaces floating inside the dark shell for contrast — that light/dark juxtaposition is the premium signal, not either tone alone.

## Concept
The canvas is never one flat color. It's a stack of tonal layers (canvas → deep → surface → elevated → raised), each a shade warmer or cooler than the last, plus one or two large, soft, low-opacity gradient glows positioned behind hero content — like Frame.io's layered radial backgrounds, but calmer. Against that dark depth, the most important content (today's briefing headline, the coach-note draft awaiting approval) sits on a warm near-white "paper" card that appears lit from above. That contrast — deep layered dark behind, a single lit-paper moment in front — is what reads as premium rather than either a flat dark dashboard or a flat light one.

## Palette

```css
/* Tonal depth stack — dark shell */
--canvas:          #0A0C0F; /* page base */
--canvas-deep:      #060708; /* deepest corners, gradient terminus */
--surface:          #14171B; /* card background */
--surface-elevated: #1B1F24; /* raised card / input */
--surface-raised:   #23272E; /* hover state, popover */
--border-hairline:  #272C32; /* 1px borders throughout the dark shell */

--text-primary:     #F3F4F5;
--text-secondary:   #9BA3AC;
--text-muted:       #68707A;

/* Gradient glows — used once or twice per screen, never tiled */
--glow-blue:   radial-gradient(60% 60% at 50% 0%, rgba(91, 141, 239, 0.22) 0%, rgba(91, 141, 239, 0) 70%);
--glow-ember:  radial-gradient(55% 55% at 100% 100%, rgba(255, 138, 92, 0.14) 0%, rgba(255, 138, 92, 0) 70%);
--canvas-gradient: radial-gradient(120% 90% at 50% -10%, #171D27 0%, #0A0C0F 45%, #060708 100%);

/* The "lit paper" surface — light tone floating inside the dark shell */
--paper:            #F6F3EC;
--paper-alt:        #ECE7DB; /* secondary band on the paper surface */
--paper-border:     #E0D9C8;
--paper-text:       #1C1B19;
--paper-text-muted: #6B6459;

/* Single chromatic accent, used for interactive/active states everywhere */
--accent:           #5B8DEF;
--accent-hover:     #7AA3F3;
--accent-gradient:  linear-gradient(135deg, #5B8DEF 0%, #8F6CF0 100%); /* for the one hero headline / primary CTA moment per screen */

/* Confidence semantics — soft gradient fills, not flat blocks */
--confidence-high-grad:   linear-gradient(135deg, #2BB88A 0%, #34D399 100%);
--confidence-medium-grad: linear-gradient(135deg, #D99A2B 0%, #FBBF24 100%);
--confidence-low-grad:    linear-gradient(135deg, #E25B6B 0%, #FB7185 100%);
--confidence-high-text:   #34D399;
--confidence-medium-text: #FBBF24;
--confidence-low-text:    #FB7185;
```

## Typography
- **Family:** Geist Sans for all UI and headings (weights 400/500/600/700); Geist Mono for every number — confidence scores, HRV, ACWR, readiness, dates, days-to-race — with tabular figures on. Non-negotiable: numbers never sit in the proportional face. One exception: Bricolage Grotesque (`--font-display`, variable weight, used at 700/800) for the verdict-first headline only, on the results screen — a single deliberate premium/iconic accent, not a general heading replacement.
- **Scale (1.2 ratio from a 16px base):** caption 12px, body 15px, body-lg 17px, heading-sm 20px, heading 28px, heading-lg 36px, display 52px, display-lg 68px (landing hero only).
- **Weight rule:** 400 body, 500 card titles/nav, 600 metric values, 700 reserved for the single landing-page hero headline (rendered with `--accent-gradient` as a text-fill, the one place a gradient touches text).
- **Tracking:** -0.02em at heading/display sizes, 0 at body, +0.04em on uppercase eyebrow labels.

## Spacing, surface, shape
- Base unit 4px: 4, 8, 12, 16, 24, 32, 48, 64, 96, 128.
- App max-width 1200px; landing page sections can go full-bleed behind a 1200px content column.
- Radius: cards 14px, the "paper" hero/briefing card 18px (slightly softer, to read as a distinct object), pills (buttons/badges) 999px, inputs 10px.
- Elevation on the dark shell: 1px `--border-hairline` only, no shadow — depth comes from the tonal stack, not shadows.
- Elevation on paper surfaces: one soft warm shadow, `0 20px 48px rgba(0,0,0,0.35)` — this is what makes the paper card feel lifted off the dark canvas, not a decorative effect used elsewhere.

## Components
- **Verdict header (results screen):** the "lit paper" card now leads with a short imperative headline (`Briefing.verdict`, e.g. "Train easy today") in `--font-display` (Bricolage Grotesque, heavy weight) at display size, not Geist Sans — the one deliberate break from "Geist everywhere," reserved for this single moment per screen. Below it: a one-line reason, 2-3 short action chips (truncated from the top 2-3 specialists' `action` text, ranked low-confidence-first), then the full summary/recommendation behind a "Read full briefing" expand.
- **Results grid (bento):** an asymmetric grid, not equal cards — the specialist whose action the verdict surfaced gets a wider tile (`md:col-span-2`). Each tile's confidence is a quiet 3-segment meter plus a visible text label ("Medium confidence"), replacing the earlier gradient pill — color alone no longer carries the meaning. Each tile gets one signature visual built only from real numeric fields on `SpecialistReport` (Load's ACWR as a radial gauge, Recovery's HRV-vs-baseline as a radial gauge, Physio's pace/HR drift as a small centered bar) — when the field is null, no visual renders, just the existing text treatment. The `action` field gets its own "Do this" strip (tinted `--accent` band, clean Geist Sans, not inline Geist Mono) so the instruction reads as a distinct, higher-priority object from the analysis paragraph above it. Details expands inline with a real measured height animation, not an instant show/hide. Hover: a 3px lift, hairline border brightening to `--text-secondary`, and a subtle cursor-following spotlight (skipped entirely under `prefers-reduced-motion`).
- **Specialist report card (older/simpler contexts, e.g. a past-date read-only view):** dark `--surface` card, 14px radius, 1px hairline border. Headline in `--text-primary`, action line in Geist Mono `--text-secondary`, findings in an expander — the original flat treatment, superseded by the bento grid above wherever that applies.
- **Today's briefing / coach-note card:** the "lit paper" treatment — `--paper` background, `--paper-text`, warm drop shadow, floats centered against the dark canvas with a `--glow-blue` or `--glow-ember` glow positioned behind one of its corners. This is the single highest-emphasis object on the page.
- **Primary action (Approve):** filled `--accent` pill, white text, no border.
- **Secondary (Edit):** ghost pill, 1px `--border-hairline` (or `--paper-border` if rendered inside the paper card), `--text-primary`/`--paper-text`.
- **Reject:** plain text link in `--confidence-low-text`, no button chrome — rejecting is a request to revise, never a filled destructive action.
- **Nav:** slim, sticky, transparent over `--canvas-gradient`, 1px `--border-hairline` bottom border appears only once scrolled.
- **Landing hero:** full-bleed `--canvas-gradient` with both glow gradients layered behind a centered headline (`--accent-gradient` text-fill) and a single `--paper` product-preview card floating below it, angled slightly and drop-shadowed — the literal expression of "dark depth behind, lit paper in front."

## Imagery
No stock photography. Decoration is the gradient glows plus a single thin-line waveform motif (abstracted HRV/pace trace) at 5–8% opacity behind hero sections — never literal or labeled. The "paper" product-preview card contains real UI screenshots of the app itself, not photography.

## Copy tone
Direct and calm, like a good coach texting before a session: short declarative sentences, second person, spells out jargon once on first use ("heart rate variability (HRV)"), never hypes a number that isn't actually concerning.

## Non-negotiables carried through implementation
- Numbers always use tabular figures (Geist Mono).
- Confidence tiers keep their existing high/medium/low meaning; only the rendering (gradient pill vs. outline) changed from the earlier draft.
- `prefers-reduced-motion` honored everywhere — gradients and glows are static, never animated loops, so reduced-motion only needs to disable transitions/entrances, not remove a persistent effect.
- Reject never gets a filled/destructive button treatment.
