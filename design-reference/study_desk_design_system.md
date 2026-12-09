---
name: "Study Desk"
description: "A warm, calm, editorial learning workspace inspired by a premium paper notebook with deep spruce focus and coral/saffron energy."
---

## Overview

Study Desk is a warm, calm, focused learning space that turns YouTube videos into structured courses. Designed like a premium physical notebook, it pairs tactile paper backgrounds with deep spruce green for sustained reading and focus, coral for primary course-generation actions, and saffron for progress, streaks, and key takeaways.

The interface feels friendly, editorial, and grounded—never a cold SaaS dashboard. Decorative elements are restrained to soft, low-opacity blurred blobs and faint paper grain. Default dark blue, purple-blue gradients, and neon glassmorphism are strictly forbidden.

## Colors

Light mode is the default, anchored on warm paper (`#FAF6EF`) and sand (`#F1EADF`) surfaces. Dark mode uses deep spruce-black (`#0D1614`, never navy) with mint primary (`#5FD3A8`) and adjusted contrast.

- **Primary (Deep Spruce / Mint):** Main interactive buttons, active links, heading accents, and selected states.
- **Accent (Coral):** Reserved for the single most important CTA on a screen (such as "Generate course") and active progress pulses.
- **Highlight (Saffron):** Used exclusively for progress rings, learning streaks, badges, and highlighted key-point markers.
- **Semantic:** Success (emerald) and Danger (rosewood) are always paired with icons and clear text labels.

```yaml
colors:
  light:
    bg: "#FAF6EF"
    on-bg: "#1B2321"
    bg-subtle: "#F1EADF"
    on-bg-subtle: "#1B2321"
    surface: "#FFFFFF"
    on-surface: "#1B2321"
    border: "#E4DACB"
    ink: "#1B2321"
    ink-muted: "#5F6B67"
    primary: "#0F4C45"
    on-primary: "#FAF6EF"
    primary-hover: "#0A3833"
    primary-soft: "#DCEBE7"
    on-primary-soft: "#0F4C45"
    accent: "#FF6A4D"
    on-accent: "#1B2321"
    accent-soft: "#FFE3DC"
    on-accent-soft: "#1B2321"
    highlight: "#F4B942"
    on-highlight: "#1B2321"
    highlight-soft: "#FDF0CC"
    on-highlight-soft: "#1B2321"
    success: "#2FA67A"
    on-success: "#1B2321"
    danger: "#C8414B"
    on-danger: "#FFFFFF"
    lilac: "#B9A7F0"
  dark:
    bg: "#0D1614"
    on-bg: "#EAF1EE"
    bg-subtle: "#121E1B"
    on-bg-subtle: "#EAF1EE"
    surface: "#172623"
    on-surface: "#EAF1EE"
    border: "#243632"
    ink: "#EAF1EE"
    ink-muted: "#98A9A3"
    primary: "#5FD3A8"
    on-primary: "#0D1614"
    primary-hover: "#49BC92"
    primary-soft: "#1B342E"
    on-primary-soft: "#EAF1EE"
    accent: "#FF7F63"
    on-accent: "#0D1614"
    accent-soft: "#3D221C"
    on-accent-soft: "#EAF1EE"
    highlight: "#F7C65A"
    on-highlight: "#0D1614"
    highlight-soft: "#362C14"
    on-highlight-soft: "#EAF1EE"
    success: "#45C496"
    on-success: "#0D1614"
    danger: "#E86A74"
    on-danger: "#0D1614"
    lilac: "#B9A7F0"
```

## Typography

Headings use **Bricolage Grotesque** (weights 600–800) with tight letter spacing for editorial warmth. UI and reading copy use **Manrope** at a 16px base with 1.6 line height, constrained to `68ch` max width for comfortable long-form reading. Timestamps, counters, and keyboard shortcuts use **JetBrains Mono**.

Icons: Lucide

```yaml
typography:
  display-lg:
    fontFamily: "Bricolage Grotesque"
    fontSize: 64px
    fontWeight: 800
    lineHeight: 70px
    letterSpacing: -1.5px
  display-lg-mobile:
    fontFamily: "Bricolage Grotesque"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 38px
    letterSpacing: -0.5px
  display-md:
    fontFamily: "Bricolage Grotesque"
    fontSize: 48px
    fontWeight: 700
    lineHeight: 54px
    letterSpacing: -1px
  display-md-mobile:
    fontFamily: "Bricolage Grotesque"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Bricolage Grotesque"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 42px
    letterSpacing: -0.75px
  headline-lg-mobile:
    fontFamily: "Bricolage Grotesque"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-md:
    fontFamily: "Bricolage Grotesque"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-sm:
    fontFamily: "Bricolage Grotesque"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  title-lg:
    fontFamily: "Manrope"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Manrope"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 29px
    letterSpacing: 0px
  body-md:
    fontFamily: "Manrope"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Manrope"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Manrope"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

Built on a strict 8px spacing grid with generous whitespace. Desktop layouts use a centered max-width container (`1200px` for marketing/dashboard, `1400px` for the 3-column learning studio) and collapse cleanly to single-column mobile-first stacks at `480px` / `768px` / `1024px` / `1280px`. All interactive touch targets are at least `44px`.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

Cards sit as crisp white paper (`#FFFFFF`) on warm paper (`#FAF6EF`) with a 1px hairline border (`#E4DACB`). Shadows are soft and warm-tinted (`rgba(27, 35, 33, 0.06)` to `0.12`), layered subtly on hover. Never use harsh black shadows, heavy gradients, or neon glassmorphism.

## Shapes

- **10px (`DEFAULT`):** Buttons, inputs, and interactive quiz options.
- **16px (`lg`):** Course cards, callout boxes, and syllabus accordions.
- **24px (`xl`):** Hero panels, URL input pills, and modals.
- **Full (`full`):** Chips, avatars, and progress badges.

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp, tactile, and 60fps—animating only `transform` and `opacity`. Standard easing is `cubic-bezier(0.22, 1, 0.36, 1)` with spring physics (`stiffness: 260, damping: 26`) for interactive controls. All animations honor `prefers-reduced-motion` by falling back to simple fades.

```yaml
motion:
  fast:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
  base:
    duration: 250ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
  slow:
    duration: 400ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
  hero:
    duration: 700ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
```

## Voice & Content Strategy

- **Tone:** Encouraging, clear, editorial, and human. Speaks like a thoughtful study partner ("Finding the key ideas...", "Ready to test what stuck?").
- **Capitalisation:** Sentence case across headings, buttons, and navigation labels.
- **Actions:** Verb-first labels ("Generate course", "Continue learning", "Mark complete", "Retry quiz").
- **Numbers & Timestamps:** Monospace `tabular-nums` for durations (`14:22`), question counters (`3 / 8`), and progress percentages (`72%`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Accordion** → `@components/accordion.html` — `accordion-single`, `accordion-group`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Skeleton** → `@components/skeleton.html` — `skeleton-text`, `skeleton-card`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Toast** → `@components/toast.html` — `toast-success`

## Do's and Don'ts

- **Do** reserve Coral (`#FF6A4D`) for the single primary CTA on a screen ("Generate course") and active progress pulses.
- **Do** use Saffron (`#F4B942`) exclusively for progress rings, streaks, badges, and key-point markers.
- **Do** pair every semantic color (success/danger) with an icon and clear text label.
- **Don't** use default dark blue, navy, purple-blue gradients, or neon glassmorphism.
- **Don't** animate width, height, or blur directly; stick to `transform` and `opacity`.
