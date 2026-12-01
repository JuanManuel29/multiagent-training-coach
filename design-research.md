# Design research — Coach's Assistant rebuild

Source: [styles.refero.design](https://styles.refero.design). Searched with: "premium sports performance", "fitness coaching athletic brand", "high contrast dark premium AI product", "editorial typography minimal premium monochrome", a "Premium Design" tag query, and a direct sport/running/training query.

No page exposed explicit tag chips (Premium Design, High Contrast, etc.) — every page carries only a one-line descriptor under its title. 8 pages were read in full; 5 other candidate URLs returned "Style not found" (Christopherdoyle, Matter of Fact, Vizcom, ©Public Image, WePresent) and are not used below — nothing from them is invented.

## All 8 pages opened

| Style | Theme | One-line descriptor | Why considered |
|---|---|---|---|
| [Strava](https://styles.refero.design/style/efdd6d8f-4488-4312-86a7-4ee8e016c83a) | Light | Athlete's logbook on warm paper | Direct sport/training relevance |
| [TWOTWO](https://styles.refero.design/style/170a690b-7424-4c2e-9d08-975725cf9261) | Light | Sports-tech, black/white + lime | Bold athletic minimalism |
| [Eight Sleep](https://styles.refero.design/style/e4e8fe86-47ed-4ddd-a6c6-2c28eae9aabe) | Mixed (dark hero + light editorial) | Recovery tech in a real bedroom | Closest functional analog (recovery/readiness scoring) |
| [Fey](https://styles.refero.design/style/a0630421-7b66-48b4-aa14-6194a3b2c2b9) | Dark | Nocturnal terminal, matte black + luminous type | Best analog for dense numeric/specialist-report data |
| [Ciridae](https://styles.refero.design/style/a1b78a21-a304-482b-8ce5-f612d95d44fe) | Dark | Void chamber with ember pulse | High-contrast dark AI-product mood |
| [Hugging Face](https://styles.refero.design/style/4363070d-02da-4954-88e4-d4a2101c5204) | Light | Friendly ML workshop on white paper | Approachable technical-product tone |
| [Apple](https://styles.refero.design/style/a48ef430-8c6a-42d8-8c53-ab7bb43cf33b) | Light | White gallery vitrine | Reference for restraint/precision |
| [Frame.io](https://styles.refero.design/style/30c3aa18-4323-4448-8ddd-3ca933fe5780) | Dark | Midnight cinema projection room | Reference for dark product-mockup cards |

## Shortlist: the 4 strongest for this project

### 1. Strava — [style reference](https://styles.refero.design/style/efdd6d8f-4488-4312-86a7-4ee8e016c83a)
- **Theme:** Light.
- **Palette:** Strava Orange `#fc5200` (CTA/emphasis), Link Blue `#0060d0`, Ink Black `#000000` (primary text), Charcoal `#43423f` (secondary text), Pewter `#64635e` (muted), Bone `#e0e0de` (hairlines), Warm Linen `#f9f8f5` (secondary surface), Paper White `#ffffff` (canvas).
- **Typography:** Single family "Boathouse" (fallback Inter/Source Sans 3), weights 400/600 only. Scale: caption 12px, body 14–16px, heading 32px. Minor Second (1.067) ratio. No letter-spacing adjustment.
- **Spacing/surfaces:** 4px base unit, max-width 1200px, section gap 64px. Flat system — zero border-radius on buttons/cards/tags, zero shadows, zero gradients. Elevation comes only from Paper White over Warm Linen plus hairline borders.
- **Components:** solid-orange primary CTA, black-outlined secondary button, plain text nav links, full-bleed outdoor photography with no overlay/radius/caption.
- **Imagery:** editorial outdoor action photography (runners, cyclists, hikers), natural color, no filters.
- **Contributes:** direct sport authenticity; a flat, honest, "unpretentious athlete" visual register; proof that a sports product can feel premium without gloss (shadows/gradients).
- **Don't copy:** the Strava-orange-as-identity (too recognizably Strava's own brand), the literal flat zero-radius system is a bit dated for a 2026 AI product, and the page's own internal contradiction (orange described as "not primary CTA" but used as exactly that).

### 2. Eight Sleep — [style reference](https://styles.refero.design/style/e4e8fe86-47ed-4ddd-a6c6-2c28eae9aabe)
- **Theme:** Mixed — full-bleed black hero bands alternating with warm, light editorial sections.
- **Palette:** Pulse Blue `#4158ee` (sole chromatic accent, used sparingly), Obsidian `#000000`, Smoke `#363636`, Graphite `#696765`, Stone `#8e8d92`, Fog Border `#ececec`, Mist Gray `#f1f2f4`, Warm Cream `#f9f8f7`, Paper White `#ffffff`.
- **Typography:** Single family NeueMontreal, weights 300/400/500/700 (300 for big headlines, 400 body, 500 subheads, 700 micro-labels/nav). Minor Third (1.2) scale from an 18px base; display at 115px/300 weight, tight tracking (-0.02em) at display sizes.
- **Spacing/surfaces:** 4px base, max-width 1280px, generous 80–120px section gaps. 12px card radius, 9999px pill buttons, hairline (1px) borders only, no borders thicker than 1px.
- **Components:** a 50/50 split "quiz/onboarding panel" (photo left, stacked option buttons right) — structurally very close to a health-readiness decision flow; feature cards with 12px radius; pill CTAs that invert white-on-black / black-on-white depending on section.
- **Imagery:** warm, lived-in bedroom photography, natural light, the product always shown in a real home, never a studio background.
- **Contributes:** the closest functional sibling in this set — it's a recovery/readiness product. The light-weight-headline + warm-editorial-photography pairing, and especially the quiz/option-panel pattern, map directly onto the HITL approve/edit/reject flow and onboarding.
- **Don't copy:** Pulse Blue `#4158ee` itself (too identifiable as Eight Sleep's own brand blue), and the page's own shadow contradiction (0.05-opacity limit vs. an 0.08-opacity product card) — pick one elevation rule, not both.

### 3. Fey — [style reference](https://styles.refero.design/style/a0630421-7b66-48b4-aa14-6194a3b2c2b9)
- **Theme:** Dark.
- **Palette:** Fey Ink `#0b0b0b` (canvas), Fey Charcoal `#191919` (card), Fey Obsidian `#131313` (elevated/input), Fey Graphite `#868f97` (secondary text), Fey Mist `#cccccc`, Fey White `#ffffff`; accents Fey Signal `#479ffa` (active nav underline), Fey Growth `#4ebe96` (positive/"Buy" pill), Fey Ember gradient `#ffa16c → #551b10`.
- **Typography:** Single family Calibre, weights 400/500/600/700, tabular numerals on (`tnum`), tight tracking at large sizes (-0.08em at 48–54px). Scale runs 10px caption to 54px display.
- **Spacing/surfaces:** max-width 1200px, section gap 64px, card padding 18–24px. 16px card radius, 99px pill nav/buttons, 6–10px small-element radius.
- **Components:** an "insider transaction card" (avatar + name + Buy/Sell colored pill) is structurally almost identical to a specialist-report card (icon + label + confidence badge); a pill nav bar with a colored underline for the active state; a ticker-style large tabular-numeral price display.
- **Imagery:** mostly UI/data mockups, not photography — a 3D rock sculpture is the one non-UI visual, warm/cool rim-lit.
- **Contributes:** the best model in this set for a *data-dense, numeric, confidence-badged* interface — which is exactly what the specialist report cards and briefing are. Tabular numerals, a signal-color system (one blue for "active/selected," one green for "good"), and card-based data rows translate directly.
- **Don't copy:** the heavy black halo shadows (`0 0 44px rgba(0,0,0,0.8)`) — too glossy/gamer-ish for a coaching-trust product; also don't adopt finance-specific color connotations (green=buy/red=sell) literally, since confidence (high/medium/low) needs its own mapping.

### 4. TWOTWO — [style reference](https://styles.refero.design/style/170a690b-7424-4c2e-9d08-975725cf9261)
- **Theme:** Light.
- **Palette:** Voltage Lime `#e3fc03` (sole CTA/accent, 18.2:1 contrast on black), Obsidian `#000000`, Graphite `#323232`, Concrete `#e6e6e6`, Paper White `#ffffff`.
- **Typography:** Whyte family (Regular/Book/Inktrap variants), weight 400 only — explicitly bans bold/600+ on headlines. Minor Third (1.2) scale, tight tracking on display (-1.44px at 72px). Uppercase, tracked (~0.04em) nav/footer labels.
- **Spacing/surfaces:** compact 4px base, max-width 1280px, section gap 64px. Two-radius system only: 50px (pills: buttons/inputs/tags) and 16px (static: cards/images). No shadows — elevation via 1px black borders on white only.
- **Components:** pill CTA with no border/shadow; product card with 1px black border + 16px image radius + hairline divider between title/price; uppercase tracked nav with thin stroke icons.
- **Imagery:** studio product photography on light-gray seamless backdrop — no lifestyle, no athletes, no illustration.
- **Contributes:** proof that a single bold accent + strict black/white base + one weight (400 everywhere) can read as confident and athletic without needing gradients or shadows at all — a useful counterweight to Fey's glow-heavy dark mode.
- **Don't copy:** Voltage Lime itself (too close to TWOTWO's own identity, and clashes with health/confidence color semantics), and the "single weight everywhere" rule is too restrictive for a text-heavy briefing UI that needs real hierarchy.

## Synthesis note
No single brand is cloned. The two directions below (see `DESIGN.md`) recombine: Fey's data-card/tabular-numeral discipline + Eight Sleep's warm editorial restraint and quiz-panel pattern + Strava's authentic outdoor-sport register + TWOTWO's confidence in a single accent color — into two new, distinct palettes and type pairings, neither of which reuses any source's named brand color.
