# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Student / Prospective Applicant (Primary):** Current Cebu City College Scholarship Program (CCCSP) scholars (from a population of roughly 37,000 affected scholars) checking allowance release status, school billing clearance, and queue position online instead of queuing in person at the CCCSP office; also prospective applicants checking whether they likely qualify before submitting a formal physical application.
- **CCCSP Staff:** Office personnel who record and verify partner-school billing submissions, track overdue schools, and update student allowance claim statuses.
- **System Administrator:** Maintains master lists of partner schools, academic terms, configurable eligibility rules, and published FAQ content, and provisions staff/admin accounts.

## Product Purpose

TrackEd Cebu exists to close the visibility gap in the Cebu City College Scholarship Program (CCCSP), where delayed partner-school billing submissions and the lack of a centralized tracker left thousands of scholars unable to know their allowance status without following up in person. Success means scholars can self-serve accurate allowance and school-billing status online using a reference number, prospective applicants get clear rule-based eligibility guidance before applying, and CCCSP staff can identify delinquent partner schools sorted by days overdue.

## Positioning

Unlike generic scholarship portals or informal announcements, TrackEd Cebu ties each scholar's allowance pipeline directly to their partner school's term billing clearance and exposes a transparent, auditable status progression—separating school-side billing delays from office-side release processing while keeping eligibility pre-checks strictly rule-based and explainable (no black-box AI/ML).

## Operating Context

- **Scholar access:** Primarily mobile-first web on budget smartphones and mobile data connections, often checked repeatedly during semester billing and release periods.
- **Staff & Admin access:** Primarily desktop web at the CCCSP office during batch billing verification and claim status updates.
- **Real-world workflow:** Partner tertiary schools submit physical/formal billing documents per academic term; CCCSP staff manually enter billing records during the pilot; prospective applicants still submit formal physical scholarship applications outside the system.
- **Language:** English UI.

## Capabilities and Constraints

- **Implemented in current codebase (Django + PostgreSQL/Supabase):**
  - Account Management (F-01, F-02, F-03): Public student registration, session login/logout, role-based access (`student`, `staff`), and basic profile editing.
  - Allowance Status Tracker (partial F-04, F-05, F-09): Staff CRUD for allowance records, reference number lookup, progress tracker, and status history logging.
- **Planned / SDD target scope not yet built:**
  - Full SDD Account & Profile model: Distinct `ADMIN` role, email-based login with DB-enforced unique email, and student academic profiles linked to partner `SCHOOL` (`course`, `year_level` 1–6, student-level `reference_number`).
  - SDD Allowance Claim pipeline & gating: `ACADEMIC_TERM` table, `AWAITING_BILLING → IN_QUEUE → FOR_RELEASE → RELEASED` forward-only statuses, `queue_position` (unique per term while `IN_QUEUE`), billing-submission gate before `FOR_RELEASE`/`RELEASED`, and `old_status`/`new_status` audit logging.
  - Admin Billing Dashboard (F-08, F-09): Partner `SCHOOL` master list, per-term `BILLING_SUBMISSION` tracking (`PENDING`/`SUBMITTED`, due/submitted dates), automatic days-late calculation (`GREATEST(0, DATEDIFF(COALESCE(submitted_date, CURRENT_DATE), due_date))`), and descending overdue sorting.
  - Eligibility Pre-Checker (F-06, F-07): 4-answer questionnaire (residency, school history, income bracket, existing scholarships) evaluated against DB-stored, non-deletable `ELIGIBILITY_RULE` records, returning `LIKELY_ELIGIBLE` or `LIKELY_NOT_ELIGIBLE` with itemized failure reasons and check history.
  - Notifications & FAQ (F-10, F-11): Automated in-app `NOTIFICATION` records on every claim status change and a searchable, admin-managed `FAQ` repository filtered by `is_published`.
- **Hard product limitations:**
  - Does not process, hold, or disburse scholarship funds.
  - Does not connect directly to Cebu City's official internal CCCSP database.
  - Partner-school billing records are entered manually by CCCSP staff during the pilot, which covers selected partner schools in Cebu City.
  - Eligibility pre-checker results are non-binding advisory outcomes only; no AI/ML models are used, and running a check never creates or submits an application.
- **Privacy & security constraints:**
  - Students may only view their own allowance claims and notifications; reference lookup must not leak other scholars' records.
  - Only staff/admin may change billing submissions and claim statuses; only admin may manage schools, terms, eligibility rules, and FAQs.

## Brand Commitments

- **Name:** TrackEd Cebu — *CCCSP Scholarship Tracking and Eligibility System*.
- **Voice & tone:** Plain, reassuring civic tone—clear, direct, and free of bureaucratic jargon, especially when explaining delays, billing holds, or eligibility failure reasons.
- **Institutional disclaimers:** Eligibility pre-checker outcomes must always be framed as non-binding advisory guidance ("likely eligible" / "likely not eligible"), never official approval.

## Evidence on Hand

- **Software Design Document (SDD v1.0):** Defines full feature list (F-01–F-11), 26 business rules (BR-01–BR-26), and 12-table ERD/data dictionary.
- **Working Django prototype:** `accounts/` and `allowances/` apps with PostgreSQL/Supabase support, Row Level Security (`enable_rls`), custom error pages (`templates/400.html`–`500.html`), and automated test suites (`accounts/tests.py`, `allowances/tests/`).
- **Project documentation:** `README.md`, `docs/TrackEd-Cebu-Canedo-James-G2-PD3.pdf`, `docs/folder/TrackEd-Cebu-Canedo-James-G2-PD2.pdf`.
- **Explicit absences (must not be fabricated):** No official Cebu City Government or CCCSP seals/logos, no live scholar records, no real partner-school billing data, and no real testimonials or official city endorsements are on hand; pilot/demo data only.

## Product Principles

1. **Clarity over mystery:** Always explain *why* an allowance is waiting (e.g., partner school billing pending vs. in release queue) and *why* an eligibility rule failed.
2. **Self-service first, mobile-ready:** Every scholar task—checking status, reading notifications, pre-checking eligibility, finding requirements—must work fast on a modest phone and slow connection without a trip to the office.
3. **Accountable workflows for staff:** Every status change and billing update is structured, gated by real prerequisites, and logged so office staff can spot delinquent schools immediately and maintain an audit trail.
4. **Honest boundaries:** Never imply official fund disbursement, direct city database integration, or binding scholarship approval.

## Accessibility & Inclusion

- Target **WCAG 2.1 AA** compliance across both scholar-facing and staff/admin screens.
- Support mobile-first, low-bandwidth usage for scholars (lightweight pages, clear focus states, readable status indicators that do not rely on color alone).
- Plain English copy suitable for students and office staff alike.
