# Design System — TrackEd Cebu (Cebu Civic Ledger)

<!-- impeccable:design-schema 1 -->

## Visual World

**Cebu Civic Ledger** is a committed public-sector operations interface built for high-density municipal scholarship tracking on desktop and fast, low-bandwidth mobile checks for scholars. It rejects floating drop-shadow SaaS cards on gray mist in favor of a committed deep civic navy navigation shell paired with flat, 1px hairline-ruled alabaster and white ledger surfaces.

## Color Tokens

Source of truth: [accounts/static/accounts/style.css](accounts/static/accounts/style.css)

| Role | Token | Value | Usage |
|---|---|---|---|
| Shell rail ground | `--rail-bg` | `#10233d` | Desktop sidebar rail, mobile top bar, public header, auth split panel |
| Shell rail surface | `--rail-surface` | `#173052` | Sidebar user footer, drawer button |
| Shell rail active | `--rail-active` | `#244a7a` | Active navigation item |
| Shell rail border | `--rail-border` | `#233f63` | Hairline dividers inside dark navy shell |
| Workspace ground | `--ground` | `#f5f6f8` | Page background behind flat ledger surfaces |
| Ledger paper | `--surface` | `#ffffff` | Tables, form sheets, KPI strip, clearance panel |
| Subtle header band | `--surface-subtle` | `#edf1f5` | Panel headers, table `<thead>`, disabled inputs |
| Structural hairline | `--border` | `#d5dce4` | 1px panel, table, and section dividers |
| Input border | `--border-strong` | `#b6c2d0` | Form inputs, secondary buttons |
| Primary ink | `--ink` | `#0f1c2e` | Headings, table data, primary labels |
| Secondary ink | `--ink-secondary` | `#3c4d63` | Supporting body prose, table headers |
| Muted ink | `--ink-muted` | `#52647a` | Timestamps, helper text (≥5.6:1 WCAG AA) |
| Primary action | `--accent` | `#174ea6` | Primary buttons, active tab underlines, focus rings |
| Accent hover | `--accent-hover` | `#0f3b82` | Hover state for primary buttons and links |
| Semantic OK | `--ok-bg` / `--ok-ink` | `#e6f4ea` / `#12522b` | `Released`, `Submitted`, `Likely eligible`, `Active` |
| Semantic Info | `--info-bg` / `--info-ink` | `#e8f0fe` / `#174ea6` | `In queue`, unread notifications, advisory banner |
| Semantic Warning | `--warn-bg` / `--warn-ink` | `#fef3c7` / `#7a3e00` | `For release`, pending billing gate |
| Semantic Error | `--err-bg` / `--err-ink` | `#fde8e8` / `#991b1b` | Overdue days, `Likely not eligible`, validation errors |

## Typography

- **Brand wordmark family:** `Archivo` (800/600, `-0.025em` tracking) paired with `JetBrains Mono` (`0.625rem`, `0.11em` tracking) for the `CCCSP · LEDGER` sub-label inside [_brand_lockup.html](accounts/templates/accounts/_brand_lockup.html).
- **Primary UI family:** `Public Sans`, falling back to `"Segoe UI", system-ui, sans-serif`.
- **Monospace data family:** `JetBrains Mono` — used strictly for reference numbers (`CCCSP-2026-...`), queue positions (`#1`), rule codes (`RES_CEBU`), school years, and amounts.
- **Fixed Operate scale:** H1 `1.625rem` (700, `-0.02em`), H2 `0.9375rem–1.05rem` (700), Body `0.9375rem` (15px), Table/Ledger `0.875rem` (14px), Table `<th>` `0.72rem` uppercase (`0.05em`).
- **Tabular numerals:** `font-variant-numeric: tabular-nums` enforced on all table cells, KPI counts, queue numbers, and overdue counters.
- **Read measure:** FAQ & requirements prose constrained to `72ch`.

## Shell & Layout

- **Authenticated desktop (`> 960px`):** `248px` sticky deep-navy sidebar rail (`#10233d`) with grouped navigation (`Workspace`, `Program & Guides`, `Administration`) + bottom user identity footer, beside a `1180px` max-width workspace column.
- **Authenticated mobile (`<= 960px`):** Collapses to a sticky `56px` deep-navy bar with a zero-JS native `<details>` navigation drawer.
- **Public routes (`/login/`, `/register/`, `/eligibility/`, `/faq/`):** Deep-navy top civic bar; `/login/` uses an asymmetric 2-column split panel.
- **No floating card bloat:** Zero heavy drop-shadows, zero decorative eyebrows/kickers above headings, and hairline-divided KPI strips (`.kpi-strip`) + flat ledger tables (`.ledger-table`).

## Signature Component — Gated Clearance Track

Implemented in [allowances/templates/allowances/_clearance_track.html](allowances/templates/allowances/_clearance_track.html) and rendered on both the Student Dashboard and Allowance Detail ledger:
- Displays all 4 sequential SDD stages (`01 Awaiting billing`, `02 In queue`, `03 For release`, `04 Released`) in a horizontal grid (stacking vertically on mobile).
- Places a live **School Billing Gate** node directly between `In queue` and `For release`, showing lock/check state, due/submitted date, and overdue count so scholars and staff immediately see whether partner-school billing is blocking release.
