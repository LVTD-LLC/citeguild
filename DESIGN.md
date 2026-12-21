---
version: alpha
name: "CiteGuild"
description: "Editorial index: warm paper, ink, serif display, mono metadata, one vermilion accent, and a highlighter mark for cited passages."
colors:
  paper: "#F6F4EE"
  sunk: "#EEEBE2"
  raised: "#FDFCF9"
  ink: "#191815"
  ink-soft: "#45423B"
  mute: "#6A665D"
  rule: "#DEDACF"
  rule-strong: "#C2BDB0"
  accent: "#BF3B14"
  accent-strong: "#9F2F0D"
  on-accent: "#FFFFFF"
  mark: "#FFE17A"
  on-mark: "#191815"
  ok: "#1D6A39"
  ok-soft: "#E1EFE2"
  warn: "#835400"
  warn-soft: "#F6EACC"
  danger: "#B3261E"
  danger-soft: "#F9E2DF"
  code: "#14130F"
  on-code: "#F2EFE6"
  code-mute: "#A39E91"
colors-dark:
  paper: "#121110"
  sunk: "#0C0B0A"
  raised: "#1B1A18"
  ink: "#F2EFE6"
  ink-soft: "#D3CEC1"
  mute: "#A19C8F"
  rule: "#2C2A26"
  rule-strong: "#47433C"
  accent: "#FF7C4F"
  accent-strong: "#FF9A76"
  on-accent: "#1C0D06"
  mark: "#F6D553"
  ok: "#7ED79A"
  ok-soft: "#13271A"
  warn: "#F1C46B"
  warn-soft: "#2A210F"
  danger: "#FF8D83"
  danger-soft: "#2F1614"
typography:
  display:
    fontFamily: Instrument Serif, Iowan Old Style, Georgia, serif
    fontSize: 80px
    fontWeight: 400
    lineHeight: 1.02
    letterSpacing: -0.015em
  headline-lg:
    fontFamily: Instrument Serif, Iowan Old Style, Georgia, serif
    fontSize: 48px
    fontWeight: 400
    lineHeight: 1.06
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Instrument Serif, Iowan Old Style, Georgia, serif
    fontSize: 28px
    fontWeight: 400
    lineHeight: 1.2
  body-lg:
    fontFamily: Geist, ui-sans-serif, system-ui, sans-serif
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.75
  body-md:
    fontFamily: Geist, ui-sans-serif, system-ui, sans-serif
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.75
  body-sm:
    fontFamily: Geist, ui-sans-serif, system-ui, sans-serif
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.6
  label-md:
    fontFamily: Geist, ui-sans-serif, system-ui, sans-serif
    fontSize: 14px
    fontWeight: 500
    lineHeight: 1.3
  meta:
    fontFamily: Geist Mono, ui-monospace, Menlo, Consolas, monospace
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: 0.025em
  code-sm:
    fontFamily: Geist Mono, ui-monospace, Menlo, Consolas, monospace
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.85
rounded:
  none: 0px
  sm: 3px
  md: 8px
  lg: 12px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
  section-y: 112px
  gutter: 48px
  frame: 1216px
  app: 1152px
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.label-md}"
    rounded: "{rounded.full}"
  button-secondary:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.ink}"
    borderColor: "{colors.rule-strong}"
    rounded: "{rounded.full}"
  button-accent:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.full}"
  button-danger:
    backgroundColor: "{colors.danger-soft}"
    textColor: "{colors.danger}"
    rounded: "{rounded.full}"
  input:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.ink}"
    borderColor: "{colors.rule-strong}"
    rounded: "{rounded.md}"
  card:
    backgroundColor: "{colors.raised}"
    borderColor: "{colors.rule}"
    rounded: "{rounded.lg}"
  code-panel:
    backgroundColor: "{colors.code}"
    textColor: "{colors.on-code}"
    rounded: "{rounded.lg}"
---

# CiteGuild Design System

## Overview

CiteGuild looks like a well-kept reference index: warm paper, near-black ink,
a serif for anything that should be read as a statement, and a monospace for
anything that is a fact about the system (counts, hosts, timestamps, commands).
One vermilion accent marks the single most important thing in view. A yellow
highlighter mark is reserved for one idea: a passage that was cited.

The product serves two readers. Publishers want to know that their articles
are indexed and what was linked. People who write with agents want to see the
exact call that returns sources. Both should feel they are looking at an
honest instrument, not an advertisement. Show the real tool call, the real
states, and the real limits.

The source of truth for values is `frontend/src/styles/index.css`. Templates
use semantic Tailwind utilities generated from those variables (`bg-paper`,
`text-ink`, `border-rule`, `text-accent`) and the `app-*` component classes.
Light and dark mode are one palette swap on `.dark`, so templates do not carry
`dark:` variants. Do not use Tailwind's raw gray, green, or slate scales.

## Brand assets

The vermilion icon pairs a serif C with closing quotation marks. Keep the same
colours in both themes. The master SVG, browser icons and downloadable
[media kit](apps/core/static/images/citeguild-media-kit.zip) live in
`apps/core/static/images/`. The kit includes outlined SVGs and PNGs. Keep
its exports in sync with the deployed artwork when updating the brand.

The open book illustration uses the same registration ticks as the public
frame. Keep the headline and wordmark inside the frame. Use a 1200 × 630 PNG
from `images/meta/` for each public share card and describe its text in the
image alt tags. Posts can override the guides card in their frontmatter.

## Colors

| Role | Utility | Use |
| --- | --- | --- |
| Paper | `bg-paper` | Page background |
| Sunk | `bg-sunk` | Quiet wells: panels, hover fills, read-only fields |
| Raised | `bg-raised` | Cards, inputs, dialogs, secondary buttons |
| Ink | `text-ink` | Headings, primary text, primary button fill |
| Ink soft | `text-ink-soft` | Body copy |
| Mute | `text-mute` | Metadata, help text, placeholders |
| Rule | `border-rule` | Hairlines between regions |
| Rule strong | `border-rule-strong` | Control borders |
| Accent | `text-accent`, `bg-accent` | Links, one emphasised word, active tab, the key number |
| Mark | `app-mark` | Highlighter for a cited passage only |
| Ok / warn / danger | `app-badge-*`, `app-alert-*` | Status, always paired with a text label |
| Code | `bg-code` + `text-on-code` | Terminal and request panels; dark in both themes |

Checked contrast pairs (WCAG AA for normal text): ink, ink-soft, and mute on
paper, sunk, and raised; accent on paper and raised; on-accent on accent;
ok/warn/danger on their soft fills; on-code and code-mute on code; the same
roles in the dark palette. Recheck a pair before introducing a new one.

Accent is scarce. A screen should have one accent-filled control at most; the
default primary action is the ink button.

## Typography

- **Display and headings:** Instrument Serif, weight 400 only. Italic is the
  emphasis device, used on one or two words in a hero (`<em class="text-accent">`).
  Never fake a bold serif.
- **Body and UI:** Geist (variable). 16px/1.75 for prose, 14px for controls
  and dense rows.
- **Metadata and code:** Geist Mono at 12 to 13px. Use `app-meta` for
  timestamps, counts, hosts, file names, and identifiers.
- Fonts are self-hosted from `frontend/static/fonts/` (copied from
  `@fontsource` packages by `scripts/copy-vendor-assets.mjs`). No remote font
  or image requests.

Classes: `app-display` (marketing hero only), `app-h2`, `app-h3`, `app-title`
(product page heading), `app-section-title` (sans, product sections),
`app-lede`, `app-meta`, `app-label-caps` (table headers only), `app-link`,
`app-prose` (Markdown and legal content).

Keep prose to roughly 45 to 75 characters with `max-w-[..ch]`. Product
headings use `app-title`, not the fluid display size. Do not put an uppercase
eyebrow above every section; a heading is enough.

## Layout

- **Public pages** sit in the frame: `app-frame` (1216px, vertical hairlines
  on both sides) with `app-gutter` padding. Sections are separated by
  `app-band`, a horizontal hairline with registration ticks where it meets the
  frame. Multi-column content is laid out as ruled cells (`border-r`,
  `border-t` on `border-rule`) rather than as floating cards.
- **Heroes are single column and centred.** The product demonstration comes in
  the next band, full width. Do not build a split hero with a product card on
  the right.
- **Product pages** use a plain `max-w-6xl` column with `px-5 sm:px-8`, a
  compact header (`app-title` plus one line of context and the primary
  action), then sections separated by hairlines. Lists of things are rows
  with dividers, not a grid of cards. Wide tables scroll inside their own
  container and collapse to stacked rows below `md`.
- **Auth pages** extend `base_auth.html`: wordmark, one centred column
  (`max-w-md`), no marketing navigation.
- Section rhythm on public pages is `py-20 lg:py-28`. Dense product sections
  use `py-8` to `py-10`.

## Elevation & Depth

Flat. Depth comes from hairlines and from the three surface tones. No drop
shadows on cards, no blur, no glass, no gradient fills, no glows. Dialogs get a
`rule-strong` border and a dimmed backdrop.

## Shapes

- Buttons and badges are pills (`rounded-full`).
- Inputs use 8px corners; cards, panels, dialogs, and code panels use 12px.
- Nothing is rounded beyond 12px except pills.
- The highlighter mark has 3px corners.

## Components

- **Buttons:** `app-button-primary` (ink), `app-button-secondary` (outlined),
  `app-button-accent` (rare), `app-button-ghost` (text), `app-button-danger`.
  Size modifiers `app-button-lg` and `app-button-sm`. Labels are verb phrases
  that say what happens: "Add site", "Copy setup prompt", "Join the waitlist".
- **Forms:** visible `app-label` above every `app-input`; `app-help` below.
  Placeholders are examples, never the label. Errors render next to the field
  in `text-danger` and are not colour-only.
- **Badges:** `app-badge` with `app-badge-ok|warn|danger` and an `app-dot`.
  Always include the state word.
- **Alerts:** `app-alert` plus a tone class. Say what happened and what to do.
- **Code panels:** `app-code-panel`, dark in both themes. Use real commands
  and real field names from the product.
- **Tabs:** `app-tab` with `aria-current="page"` (links) or
  `aria-selected="true"` (buttons).
- **Navigation links:** `app-nav-link`; the current page gets an accent
  underline via `aria-current="page"`.
- **Brand:** `components/brand.html` (mark plus serif wordmark) inside a link
  with `aria-label="Homepage"`.
- **Empty states** teach the next step and include the action that fixes them.
- **Dialogs** use the native `<dialog class="app-dialog">` element.

## Motion

Colour transitions of 150ms on interactive elements and the message toast
slide. Nothing else animates. No scroll-triggered reveals, no content hidden
until an animation runs. `prefers-reduced-motion` collapses all transitions.

## Frontend Quality Bar

- One `<h1>` per page; headings descend in order.
- Every interactive element is keyboard reachable with a visible
  `focus-visible` outline in the accent colour.
- Touch targets are at least 40px tall on product screens and 44 to 48px for
  primary marketing actions.
- Check 375px, 768px, and 1440px, in light and dark, before finishing.
- No horizontal page scroll at any width. Long URLs truncate or wrap with
  `break-all`.
- Public pages carry a unique title, a 100 to 155 character description, a
  canonical URL, Open Graph and Twitter tags (`components/seo.html`), and
  structured data that matches the visible copy.

## Do's and Don'ts

Do:

- Show the real request, the real states, and the real limits.
- Use the serif for statements, the mono for facts, the sans for everything
  else.
- Separate regions with hairlines and space.
- Say "detected citation" and "site". Say plainly that a backlink is never
  guaranteed.

Don't:

- Use gradient text, gradient blobs, glass, blur, glows, or drop shadows.
- Put a card inside a card, or a coloured stripe down one side of a box.
- Add decorative icons in tinted squares above headings.
- Use the highlighter mark for anything other than a cited passage.
- Invent metrics, testimonials, customer logos, or member counts.
- Promise rankings, placements, reciprocity, or automatic publishing.
