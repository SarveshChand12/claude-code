# Research Supervision Portal

A web application for managing PhD and Masters research journeys — from
enrolment through completion. Supervisors track their students' milestone
timelines, log supervision meetings, and keep performance notes; students
see their own progress, upcoming meetings, and submit milestone deliverables.

## Tech stack

**Backend:** FastAPI, SQLAlchemy, SQLite (dev; schema is PostgreSQL-compatible),
Alembic, JWT auth (python-jose), bcrypt password hashing (passlib).

**Frontend:** React 18 + Vite, React Router v6, Axios, date-fns. No UI
framework — hand-written CSS with variables for theming.

## Project layout

```
research-portal/
├── backend/
│   ├── main.py              FastAPI app + router registration
│   ├── database.py          SQLAlchemy engine/session
│   ├── models.py            ORM models
│   ├── schemas.py           Pydantic request/response models
│   ├── auth.py               JWT + password hashing helpers
│   ├── seed.py               Demo data seeding script
│   ├── tasks.py               APScheduler stub (overdue/upcoming checks)
│   ├── routers/               API route handlers
│   ├── services/
│   │   ├── planning.py        Milestone + meeting auto-generation
│   │   ├── email.py           Email notification stub
│   │   └── moodle.py          Moodle sync stub
│   ├── alembic/                Migrations
│   └── uploads/                 Uploaded milestone submission files
└── frontend/
    └── src/
        ├── pages/                One component per route
        ├── components/           Shared UI building blocks
        ├── context/AuthContext.jsx
        └── api/axios.js
```

## Prerequisites

- Python 3.11+
- Node.js 18+

## Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

alembic upgrade head             # create the schema
python seed.py                   # populate demo accounts + data

uvicorn main:app --reload        # http://127.0.0.1:8000
```

API docs (Swagger UI) are available at `http://127.0.0.1:8000/docs` once
the server is running.

## Frontend setup

```bash
cd frontend
npm install
npm run dev                      # http://127.0.0.1:5173
```

The Vite dev server proxies `/api` requests to `http://127.0.0.1:8000`
(see `vite.config.js`), so both servers need to be running for the app to
work in development.

## Demo accounts

Seeded by `python seed.py` (password for all: `password123`):

| Role | Email | Notes |
|---|---|---|
| Supervisor | `supervisor@uni.ac.fj` | Supervises both demo students |
| Student | `student1@uni.ac.fj` | PhD, full-time |
| Student | `student2@uni.ac.fj` | Masters, part-time |

Each student profile comes with an auto-generated milestone timeline, a
year of scheduled meetings, the first milestone marked approved, the first
three meetings pre-filled with sample notes, and two performance notes
(one shared, one supervisor-only).

Re-running `python seed.py` is safe — it skips accounts that already exist.
To start over, delete `backend/research_portal.db`, re-run
`alembic upgrade head`, then `python seed.py` again.

## Environment variables

Set these in `backend/.env` or your shell before starting the backend (all
are optional in dev — sensible defaults are used):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./research_portal.db` | SQLAlchemy connection string. Point this at a PostgreSQL URL in production — the schema is written to be portable. |
| `SECRET_KEY` | `dev-secret-key-change-in-production` | JWT signing key. **Must** be overridden in any non-local deployment. |
| `UPLOAD_DIR` | `backend/uploads` | Root directory milestone submission files are written to. |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated list of allowed frontend origins. |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `EMAIL_FROM` | unset | Used by `services/email.py` once email reminders are wired up (see below). |

## Milestone timelines

Milestones are generated automatically when a supervisor creates a student
profile (`POST /api/students/`), based on program + mode:

| Program / mode | Duration | Milestones (months from start) |
|---|---|---|
| PhD, full-time | 3 years | Proposal (3), Confirmation (12), Mid-Candidature Review (24), Final Submission (36) |
| PhD, part-time | 5 years | Proposal (6), Confirmation (18), Mid-Candidature Review (36), Final Submission (60) |
| Masters, full-time | 1.5 years | Proposal (2), Literature Review (6), Draft Thesis (14), Final Submission (18) |
| Masters, part-time | 2.5 years | Proposal (3), Literature Review (10), Draft Thesis (22), Final Submission (30) |

A year of fortnightly (or however-often-configured) meetings is generated
at the same time, based on `meeting_frequency_weeks` on the student profile.

## Extensibility

A few integration points are stubbed out but not wired live, so the app
runs standalone today and can be extended without restructuring:

- **Email reminders** — `backend/services/email.py` has a `send_email()`
  function (no-op / logs to console until `SMTP_HOST` is set) and a
  `notifications` table (`models.py`). Call sites are commented in
  `backend/tasks.py`.
- **Moodle integration** — `backend/services/moodle.py` has a
  `sync_student()` stub. `StudentProfile.moodle_user_id` /
  `moodle_course_id` columns are ready to be populated once a real Moodle
  REST API token is available.
- **Scheduled tasks** — `backend/tasks.py` wires an APScheduler instance
  that checks for overdue milestones and meetings 48h out, daily. It's not
  started automatically; uncomment the `start_scheduler()` call at the
  bottom of `main.py` to enable it.
- **Admin panel** — `GET /admin` currently returns 401 for everyone. Swap
  it for FastAPI-admin or a custom panel when one is needed.

## Notes on the API

Full route list and request/response shapes are in the auto-generated
Swagger docs at `/docs`. Auth is a JWT bearer token (24h expiry) returned
from `POST /api/auth/login`; every other route requires
`Authorization: Bearer <token>`. Supervisors can only see/act on their own
students; students can only see their own profile.
