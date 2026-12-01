"""Reusable Apple-inspired scroll-motion system for the Streamlit UI.

Streamlit reruns the whole Python script on every interaction; its own React
frontend then patches the DOM to match. That model fundamentally fights true
GSAP-ScrollTrigger-style scroll-jacking (pinned sections whose content changes
while the section itself stays fixed on screen) -- there's no persistent app
shell for a library like that to hold onto, and forcing it in produces exactly
the jank a "cinematic, premium" feel is supposed to avoid.

What IS achievable and reliable in Streamlit: IntersectionObserver-driven
scroll-reveal animations, a subtle rAF-throttled parallax accent, and
consistent, tunable easing/duration tokens. This module implements that,
injected via `st.html(..., unsafe_allow_javascript=True)` -- which (per
Streamlit 1.60's own docs) renders directly into the main page rather than an
iframe, so the script has real access to the actual app DOM, not a sandboxed
copy of it.

Usage
-----
Call `inject_motion_system()` once, near the top of the page, before anything
that should be animated is rendered. It's safe to leave in place across every
Streamlit rerun: a `window.__coachMotion` guard skips re-registering the
IntersectionObserver, but a MutationObserver keeps scanning for newly rendered
elements (e.g. a fresh set of specialist-report cards after running the
graph), so newly added content still animates in.

To make a new section reveal on scroll, wrap it in
`st.container(key="my_section")` and add `.st-key-my_section` (or a more
specific descendant selector) to REVEAL_SELECTORS below. For a group of
sibling elements that should reveal with a staggered delay (like the
specialist-report cards), give each one its own keyed container -- the scan
step assigns them an incrementing `--coach-index` in DOM order automatically,
no manual delay math needed.

Tuning
------
All motion is driven by the CSS custom properties in MOTION_TOKENS_CSS,
defined on `:root` -- change values there, not in individual rules:

  --coach-ease             easing curve for every reveal/hover transition
  --coach-duration         base transition duration
  --coach-duration-fast    shorter duration (hovers, button presses)
  --coach-stagger-step     extra delay added per staggered sibling
  --coach-reveal-distance  how far elements translate while revealing
  --coach-reveal-blur      how much elements blur while hidden
"""
from __future__ import annotations

import streamlit as st

# Elements matching any of these selectors get the scroll-reveal treatment.
# Order doesn't matter for behavior, but keeping it roughly page-order makes
# this list easier to reason about when adding a new section.
#
# Deliberately target the outer `.st-key-<name>` wrapper Streamlit generates
# for a keyed st.container(), never an internal testid like
# `stVerticalBlockBorderWrapper` -- that one doesn't exist as of Streamlit
# 1.60 (bordered containers are now marked by a non-deterministic
# st-emotion-cache-* class instead), and any internal implementation detail
# like it can silently change again on a future Streamlit upgrade. Every
# element below is selected via a `key=` passed explicitly in streamlit_app.py,
# which is a stable, public part of Streamlit's API.
REVEAL_SELECTORS = [
    ".st-key-briefing_panel",
    "[class*='st-key-report_card_']",
    ".st-key-hitl_panel",
    ".st-key-final_note_panel",
]

MOTION_TOKENS_CSS = """
:root {
    --coach-ease: cubic-bezier(0.16, 1, 0.3, 1);
    --coach-duration: 0.6s;
    --coach-duration-fast: 0.22s;
    --coach-stagger-step: 70ms;
    --coach-reveal-distance: 18px;
    --coach-reveal-blur: 6px;
    --coach-scroll: 0;
}
"""

REVEAL_CSS = """
@media (prefers-reduced-motion: no-preference) {
    .coach-reveal {
        opacity: 0;
        transform: translateY(var(--coach-reveal-distance));
        filter: blur(var(--coach-reveal-blur));
        transition:
            opacity var(--coach-duration) var(--coach-ease),
            transform var(--coach-duration) var(--coach-ease),
            filter var(--coach-duration) var(--coach-ease);
        transition-delay: calc(var(--coach-index, 0) * var(--coach-stagger-step));
        will-change: opacity, transform, filter;
    }
    .coach-reveal.coach-visible {
        opacity: 1;
        transform: translateY(0);
        filter: blur(0);
    }
}

/* prefers-reduced-motion: reduce -- content is shown immediately, no motion.
   coach-visible is added unconditionally by the JS scan step regardless of
   this media query, so there's no dependency between the two; this rule just
   ensures nothing is ever visually hidden while waiting for JS to run. */
@media (prefers-reduced-motion: reduce) {
    .coach-reveal { opacity: 1; transform: none; filter: none; }
}
"""

MICRO_INTERACTIONS_CSS = """
@media (prefers-reduced-motion: no-preference) {
    .stButton > button, .stDownloadButton > button {
        transition: transform var(--coach-duration-fast) var(--coach-ease),
                    box-shadow var(--coach-duration-fast) var(--coach-ease);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        transform: translateY(-1px);
    }
    .stButton > button:active, .stDownloadButton > button:active {
        transform: translateY(0) scale(0.97);
    }

    .st-key-briefing_panel,
    [class*="st-key-report_card_"] {
        transition: transform var(--coach-duration-fast) var(--coach-ease),
                    box-shadow var(--coach-duration-fast) var(--coach-ease);
    }
    .st-key-briefing_panel:hover,
    [class*="st-key-report_card_"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.10);
    }
}
"""

HERO_CSS = """
.st-key-hero_title {
    position: relative;
}
.st-key-hero_title h1 {
    background: linear-gradient(90deg, #10B981, #3B82F6 80%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    color: transparent;
}
@media (prefers-reduced-motion: no-preference) {
    .st-key-hero_title::before {
        content: "";
        position: absolute;
        inset: -40% -10% auto -10%;
        height: 220px;
        pointer-events: none;
        z-index: -1;
        background: radial-gradient(closest-side, rgba(16, 185, 129, 0.16), transparent 70%);
        transform: translateY(calc(var(--coach-scroll) * 0.06px));
        transition: transform 0.05s linear;
    }
    .st-key-hero_title {
        animation: coach-hero-in var(--coach-duration) var(--coach-ease) both;
    }
    @keyframes coach-hero-in {
        from { opacity: 0; transform: translateY(14px); }
        to   { opacity: 1; transform: translateY(0); }
    }
}
"""

# Idempotent across Streamlit reruns: the __coachMotion guard means the
# IntersectionObserver and scroll listener are only created once per page
# load, but scan() (re-triggered by the MutationObserver) still picks up
# elements rendered by later reruns -- e.g. specialist-report cards that
# didn't exist yet when this script first ran.
MOTION_JS = f"""
<script>
(function () {{
    const REVEAL_SELECTOR = {REVEAL_SELECTORS!r};
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function scan() {{
        const doc = window.parent && window.parent.document ? window.parent.document : document;
        const els = doc.querySelectorAll(REVEAL_SELECTOR.join(','));
        els.forEach((el, i) => {{
            if (el.dataset.coachRevealed) return;
            el.dataset.coachRevealed = '1';
            el.classList.add('coach-reveal');
            el.style.setProperty('--coach-index', i % 12);
            if (prefersReduced) {{
                el.classList.add('coach-visible');
            }} else if (window.__coachObserver) {{
                window.__coachObserver.observe(el);
            }}
        }});
    }}

    if (window.__coachMotion) {{
        scan();
        return;
    }}
    window.__coachMotion = true;

    const doc = window.parent && window.parent.document ? window.parent.document : document;

    if (!prefersReduced) {{
        window.__coachObserver = new IntersectionObserver((entries) => {{
            entries.forEach((entry) => {{
                if (entry.isIntersecting) {{
                    entry.target.classList.add('coach-visible');
                    window.__coachObserver.unobserve(entry.target);
                }}
            }});
        }}, {{ threshold: 0.15, rootMargin: '0px 0px -8% 0px' }});

        // Subtle parallax accent behind the hero -- rAF-throttled so it never
        // fires more than once per frame, and only touches a CSS custom
        // property (cheap, GPU-friendly transform reads it) rather than
        // triggering layout on every scroll tick.
        let ticking = false;
        function updateScrollVar(scrollTop) {{
            doc.documentElement.style.setProperty('--coach-scroll', String(scrollTop));
            ticking = false;
        }}
        function onScroll(scrollTop) {{
            if (!ticking) {{
                ticking = true;
                requestAnimationFrame(() => updateScrollVar(scrollTop));
            }}
        }}
        const scrollContainer =
            doc.querySelector('[data-testid="stMain"]') ||
            doc.querySelector('[data-testid="stAppViewContainer"]') ||
            doc.querySelector('.main');
        if (scrollContainer) {{
            scrollContainer.addEventListener('scroll', () => onScroll(scrollContainer.scrollTop), {{ passive: true }});
        }}
        (window.parent || window).addEventListener('scroll', () => onScroll((window.parent || window).scrollY), {{ passive: true }});
    }}

    scan();
    const mo = new MutationObserver(() => scan());
    mo.observe(doc.body, {{ childList: true, subtree: true }});
}})();
</script>
"""


def inject_motion_system() -> None:
    """Injects the motion tokens, reveal/hover CSS, and reveal JS. Call once
    near the top of the page, before any content that should be animated.
    """
    st.html(f"<style>{MOTION_TOKENS_CSS}{REVEAL_CSS}{MICRO_INTERACTIONS_CSS}{HERO_CSS}</style>")
    st.html(MOTION_JS, unsafe_allow_javascript=True)
