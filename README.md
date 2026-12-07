# TrackEd Cebu — CCCSP Scholarship Tracking and Eligibility System

**Live Deployment:** https://track-ed-lliq.onrender.com  
**GitHub Repository:** https://github.com/Kanyedo/TrackEd-Ca-edo-James-G02  
**Final SDD:** [docs/TrackEd-Cebu-Canedo-James-G2-SDD.pdf](docs/TrackEd-Cebu-Canedo-James-G2-SDD.pdf)

TrackEd Cebu is a web-based tracking and eligibility portal for the Cebu City College Scholarship Program (CCCSP). It implements all five SDD modules (F-01 through F-11, BR-01 through BR-26, and all 12 PostgreSQL tables):

1. **Account Management (`accounts`)** — Public student registration, email-or-username login, RBAC (`student`, `staff`, `admin`), partner school linking, and academic profile management.
2. **Allowance Status Tracker (`allowances`)** — Reference number lookup, 4-stage forward-only claim pipeline (`Awaiting billing → In queue → For release → Released`), unique per-term queue positions, school billing release gate, `old_status → new_status` audit trail, and inline **Gated Clearance Track**.
3. **Admin Billing Dashboard (`allowances`)** — Per-school, per-term billing submission tracking (`pending`/`submitted`), due/submitted dates, automatic days-late calculation, and descending overdue sorting (`/allowances/billing/`).
4. **Eligibility Pre-Checker (`portal`)** — Public 4-question advisory questionnaire evaluated against administrator-configured database rules (`/eligibility/`), displaying itemized failure reasons without creating a formal application.
5. **Notifications, FAQ & System Administration (`allowances`, `portal`)** — Automated in-app notifications on every claim status change (`/allowances/notifications/`), searchable published-only FAQ & requirements guide (`/faq/`), and admin master-data console (`/manage/`).

---

## Test Accounts (Live Site & Local Seed)

Use these seeded evaluation accounts on **https://track-ed-lliq.onrender.com/login/** (test passwords only):

| Role | Email / Username | Password | What to Test |
| --- | --- | --- | --- |
| **Student** | `student@tracked.local` / `student` | `Student1234!` | Student Dashboard (Gated Clearance Track), Reference Lookup (`CCCSP-2026-DEMO01`), Notifications, Profile, Eligibility Pre-Checker, FAQ |
| **CCCSP Staff** | `staff@tracked.local` / `staff` | `Staff1234!` | Operations Dashboard, Allowance Claims CRUD & status progression, Partner School Billing Dashboard (`/allowances/billing/`) |
| **System Administrator** | `admin@tracked.local` / `admin` | `Admin1234!` | All staff features + System Setup (`/manage/`) for Partner Schools, Academic Terms, Eligibility Rules, FAQs, and User Roles |

Public routes (no login required): `/eligibility/`, `/faq/`, `/login/`, `/register/`.  
Custom 404 check: visit any invalid URL such as `https://track-ed-lliq.onrender.com/not-a-page/`.

---

## Deployment Steps Followed (Render + Supabase PostgreSQL)

1. **Prepared production configuration (`deploy/production-settings`):**
   - Added `gunicorn`, `whitenoise`, and `dj-database-url` to `requirements.txt`.
   - Configured WhiteNoise (`WhiteNoiseMiddleware`, `STATIC_ROOT`, `CompressedStaticFilesStorage`) in `config/settings.py`.
   - Added `SECURE_PROXY_SSL_HEADER`, HTTPS cookie/redirect flags, `POSTGRES_SSLMODE=require`, and automatic `RENDER_EXTERNAL_HOSTNAME` registration for `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.
   - Created `build.sh` (installs packages, runs `collectstatic --no-input`, applies migrations with Supabase RLS enabled, and runs `seed_sdd --demo-accounts`) and `render.yaml`.
   - Merged `deploy/production-settings` → `develop` → `main` via Pull Requests.
2. **Configured hosted PostgreSQL on Supabase:**
   - Retrieved the IPv4-compatible **Session Pooler** connection parameters (`aws-1-ap-southeast-2.pooler.supabase.com`, port `5432`, database `postgres`).
3. **Deployed Web Service on Render (Singapore region):**
   - Connected GitHub repository `Kanyedo/TrackEd-Ca-edo-James-G02` deploying from branch **`main`**.
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn config.wsgi:application`
   - **Environment Variables set in Render (never committed):**
     - `PYTHON_VERSION=3.12.10`
     - `DJANGO_SECRET_KEY=<generated-secret>`
     - `DJANGO_DEBUG=False`
     - `DJANGO_SECURE_COOKIES=True`
     - `DJANGO_SECURE_SSL_REDIRECT=True`
     - `POSTGRES_SSLMODE=require`
     - `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (Supabase Session Pooler credentials)
4. **Verified live deployment:**
   - Confirmed HTTPS access at https://track-ed-lliq.onrender.com, static CSS delivery via WhiteNoise (`/static/accounts/style.css`), seeded accounts & sample data on Supabase PostgreSQL, and custom 404 page rendering with `DEBUG=False`.

---

## Local Development Setup (Windows PowerShell)

1. Create and activate a virtual environment and install dependencies:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY` plus either your PostgreSQL credentials (`POSTGRES_*`) or `DB_ENGINE=sqlite` for quick local testing. Never commit `.env`.
3. Apply migrations, seed pilot data + demo accounts, and run the dev server:
   ```powershell
   python manage.py migrate
   python manage.py seed_sdd --demo-accounts
   python manage.py runserver
   ```
4. Run automated SDD tests:
   ```powershell
   python manage.py test portal -v 2
   ```

---

## Branching Workflow

`main` holds stable, deployed code only; nothing is committed directly to `main`. `develop` is the integration branch. Work branches are created from `develop`, merged into `develop` via Pull Request, and `develop` is merged into `main` via Pull Request. Merged branches are preserved.

| Prefix | Used for | Examples in This Repo |
| --- | --- | --- |
| `feature/` | New SDD modules & UI | `feature/1-account-feature`, `feature/2-allowance-status-tracker`, `feature/3-sdd-accounts-and-schools`, `feature/4-admin-billing-and-notifications`, `feature/5-eligibility-faq-and-admin`, `feature/6-civic-ledger-ui` |
| `fix/` | Issue fixes | `fix/iss-01-supabase-rls`, `fix/iss-03-staff-role-admin` |
| `hardening/` | PD3 security & data integrity | `hardening/error-pages-and-settings`, `hardening/access-control`, `hardening/data-integrity` |
| `test/` | Automated tests | `test/core-feature-tests` |
| `deploy/` | PD4 production deployment & Final SDD | `deploy/production-settings`, `deploy/final-sdd-and-readme` |
