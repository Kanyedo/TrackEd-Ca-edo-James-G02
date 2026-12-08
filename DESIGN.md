# Design System — TrackEd Cebu (Cebu Public Service Desk)

<!-- impeccable:design-schema 1 -->

## Visual Direction

**Cebu Public Service Desk** is a public-administration web interface modeled after accessible government service portals. It uses a single full-width civic navy header bar, a crisp white workspace divided by horizontal hairline rules (without floating drop-shadow cards or marketing sidebars), high-contrast inputs and focus rings, and plain Cebu City scholarship office wording.

## Color Tokens

Source of truth: [accounts/static/accounts/style.css](accounts/static/accounts/style.css) (all colors live in `:root`).

| Role | Token | Value | Usage |
|---|---|---|---|
| Header background | `--header-bg` | `#0f172a` | Full-width top navigation bar |
| Header surface | `--header-surface` | `#1e293b` | Mobile menu button and active drawer row |
| Header border | `--header-border` | `#334155` | Dividers inside top header and mobile drawer |
| Header ink / muted | `--header-ink` / `--header-muted` | `#ffffff` / `#cbd5e1` | Header text and secondary links |
| Header active indicator | `--header-active` | `#38bdf8` | Bottom bar under current page link |
| Page canvas | `--bg` | `#ffffff` | Primary reading and operations workspace |
| Subtle band | `--bg-subtle` | `#f4f6f8` | Table headers, footer, empty state background |
| Row hover | `--bg-hover` | `#f8fafc` | Table row hover |
| Structural hairline | `--border` | `#cbd5e1` | Horizontal rules, table row borders, tabs |
| Input border | `--border-input` | `#64748b` | 2px form field & secondary button borders (≥4.7:1 on `#fff`) |
| Primary / secondary / muted ink | `--ink` / `--ink-secondary` / `--ink-muted` | `#0b1220` / `#334155` / `#475569` | Body copy, headings, labels, helper text (all ≥7:1 on `#fff`) |
| Primary civic action | `--accent` / `--accent-hover` | `#0369a1` / `#075985` | Primary buttons, links, header underline |
| Destructive action | `--danger` / `--danger-hover` | `#b91c1c` / `#991b1b` | Delete confirmations |
| Focus ring | `--focus-outer` / `--focus-inner` | `#f59e0b` / `#0f172a` | High-contrast 3px keyboard focus outline across light and dark surfaces |
| Unread badge | `--unread-badge-bg` | `#b45309` | Notification count badge (`#fff` text = 5.02:1 WCAG AA) |
| Semantic OK | `--ok-bg` / `--ok-ink` / `--ok-border` | `#e6f4ea` / `#13532c` / `#86c79c` | Released, Submitted, Likely eligible, Active |
| Semantic Info | `--info-bg` / `--info-ink` / `--info-border` | `#e0f2fe` / `#075985` / `#7dd3fc` | In queue, informational callouts |
| Semantic Warning | `--warn-bg` / `--warn-ink` / `--warn-border` | `#fef3c7` / `#78350f` / `#e5b84b` | For release, Pending school billing gate |
| Semantic Error | `--err-bg` / `--err-ink` / `--err-border` | `#fee2e2` / `#991b1b` / `#ef9a9a` | Overdue, Likely not eligible, validation errors |

## Typography

- **Primary UI family:** `Atkinson Hyperlegible` (`400`, `700`), falling back to `"Segoe UI", system-ui, -apple-system, sans-serif`. Chosen for unmistakable character distinction (`0/O`, `1/I/l`) in student reference numbers.
- **Monospace data family:** System stack (`ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`) used strictly for reference codes and tabular figures (`font-variant-numeric: tabular-nums`).
- **Scale & casing:** `16px` base body, `1.75rem` H1, `1.2rem` H2, `0.9375rem` table/button text. Sentence case throughout (no all-caps tracked labels, no middle-dot taglines, no decorative arrows on buttons or links).

## Layout, Spacing & Reusable Components

- **8px spacing scale:** `--space-1` (`4px`) through `--space-7` (`48px`).
- **Width rules:** Reading/form columns capped at `720px` (`.measure-reading`) or `480px` (`.measure-narrow`), left-aligned; staff/admin tables expand to `1180px` (`--width-wide`).
- **Navigation shell (`accounts/templates/accounts/base.html`):** Skip-to-main-content link (`.skip-link`), full-width `#0f172a` header with `aria-current="page"`, and `<details class="nav-drawer">` on `<=900px` viewports with Escape/outside-tap dismissal (`accounts/static/accounts/forms.js`).
- **Reusable form field (`accounts/templates/accounts/_form_field.html`):** Renders `id="{{ field.auto_id }}_helptext"` matching Django's `aria-describedby`, explicit `(optional)` labels, `44px` minimum input heights, and `2px` input borders.
- **Allowance clearance track (`allowances/templates/allowances/_clearance_track.html`):** Displays a plain-English "What happens next" status notice above the 4-stage pipeline and inline Partner School Billing Gate; stacks vertically below `1020px`.
- **Responsive data tables (`.table-wrap .data-table.data-table-stacked`):** Full-width tables on desktop (`1180px`) convert to key-value stacked rows with `data-label` headings below `640px` so mobile users never hit horizontal table clipping.
- **Error templates (`templates/error_base.html`, `400.html`, `403.html`, `403_csrf.html`, `404.html`, `500.html`):** Standalone civic error layout with explicit error code, heading, and recovery link (`500.html` remains context-free).
- **Accessibility invariants:** `44px` minimum touch targets on primary buttons, inputs, links, and mobile controls; `role="alert"` on error banners; `@media (prefers-reduced-motion: reduce)` and `@media (forced-colors: active)` support.
