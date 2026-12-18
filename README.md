# SupportFlow

SupportFlow is a complete multi-tenant customer support portfolio application. Separate organizations handle tickets, public conversations, agent-only notes, explicit workflow transitions, first-response deadlines, memberships, audit history, live metrics, and permission-scoped CSV exports.

![SupportFlow dashboard](docs/screenshots/dashboard.png)

## Stack

- Python 3.13, Django 6.1, Django REST Framework 3.18, PostgreSQL 17
- React 19, TypeScript, Vite 8, TanStack Query, Tailwind CSS 4
- Session authentication with Django CSRF protection
- Docker Compose for the application and database
- Ruff, MyPy, ESLint, TypeScript, Pytest, Playwright, and GitHub Actions

Dependencies are exactly resolved in `backend/uv.lock` and `frontend/package-lock.json`.

## One-command startup

Prerequisite: Docker with Compose.

```bash
docker compose up --build
```

Open [http://localhost:5173](http://localhost:5173). The API is at [http://localhost:8000/api/](http://localhost:8000/api/) and interactive API documentation is at [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/). Migrations and idempotent synthetic demo seeding run at backend startup.

If a port is occupied:

```bash
BACKEND_PORT=18000 FRONTEND_PORT=15173 \
CSRF_TRUSTED_ORIGINS=http://localhost:15173 docker compose up --build
```

Copy `.env.example` to `.env` before changing defaults. The example contains no real secrets.

## Demo accounts

All demo accounts use password `SupportFlow!Demo1`.

| Organization | Role | Email |
|---|---|---|
| Acme Solar | Owner | `acme.owner@example.com` |
| Acme Solar | Agent | `acme.agent@example.com` |
| Acme Solar | Requester | `acme.requester@example.com` |
| Globex Logistics | Owner | `globex.owner@example.com` |
| Globex Logistics | Agent | `globex.agent@example.com` |
| Globex Logistics | Requester | `globex.requester@example.com` |

The organizations contain only synthetic people, tickets, and conversations.

## Five-minute walkthrough

1. Sign in as the Acme requester. Open **Ticket inbox**, create a high-priority ticket, and note its four-hour first-response deadline.
2. Sign out and use the Acme agent. Find the ticket with search and assign it to yourself.
3. Send a customer-visible reply. The first-response timestamp and metrics update from the database.
4. Add an amber **Internal note**. Sign back in as the requester to verify it is absent from the conversation and every requester API response.
5. As the agent, move the ticket through **Triaged**, **In progress**, and **Resolved**. Inspect the audit timeline, dashboard metrics, overdue filter, and CSV export.
6. As an owner, open **Organization** to add existing users, change roles, or remove members. The last owner cannot be removed or demoted.
7. Switch to Globex and confirm that Acme tickets, metrics, members, notes, and exports are isolated.

## Workflow and SLA

The state machine is:

```text
new → triaged → in_progress → resolved → closed
                         ↑          |
                         └── reopen ┘
```

Other transitions return `400` and make no change. First-response deadlines use a documented 24/7 calendar-time policy: urgent 1 hour, high 4 hours, normal 12 hours, and low 24 hours. Nights, weekends, and holidays count. The exact deadline is not overdue; the first instant after it is.

## Verification

Most recent local run (2026-12-18, `/Users/peto/Projects/SupportFlow`):

- Backend Ruff lint and format: passed (`apps` + `supportflow`)
- Backend MyPy: passed, 33 source files
- PostgreSQL Pytest suite: **26 passed** in 25.57s (`docker compose --profile test run --rm backend-test`)
- Frontend ESLint and TypeScript: passed
- Frontend production build: passed (323.14 kB JavaScript, 99.86 kB gzip)
- Playwright Chromium workflow: **1 passed** in 3.8s (`PLAYWRIGHT_BASE_URL=http://127.0.0.1:15173`)
- Docker Compose smoke: frontend `200`, CSRF `200` on ports `15173` / `18000` (defaults busy)

Run the checks yourself:

```bash
# PostgreSQL-backed test suite
docker compose --profile test run --rm --build backend-test

# Backend static checks
cd backend
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run python manage.py makemigrations --check --dry-run

# Frontend checks
cd ../frontend
npm ci
npm run lint
npm run typecheck
npm run build
npx playwright install chromium
npm run test:e2e
```

The GitHub Actions workflow runs the same lint, type, migration, PostgreSQL, build, and browser gates.

## Documentation

- [Permission matrix](docs/permissions.md)
- [Architecture, tenancy, query design, and tradeoffs](docs/architecture.md)
- [API guide and examples](docs/api.md)
- Runtime OpenAPI: `/api/schema/` and `/api/docs/`

## Local development without application containers

Keep PostgreSQL running and set `DATABASE_URL` to it.

```bash
cd backend
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver

# another terminal
cd frontend
npm ci
npm run dev
```

Timestamps are stored as UTC-aware PostgreSQL values and displayed explicitly as UTC in the client.

## Deployment

1. Set a strong `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, exact `DJANGO_ALLOWED_HOSTS`, HTTPS `CSRF_TRUSTED_ORIGINS`, and a managed PostgreSQL `DATABASE_URL`.
2. Set `SEED_DEMO=false`. Build the backend `production` and frontend `production` Docker targets.
3. Put the service behind TLS. The frontend Nginx configuration proxies `/api/` to Django, keeping session and CSRF cookies same-origin.
4. Run migrations as a release task before shifting traffic. Use at least two application replicas and configure database connection limits for the selected worker count.
5. Back up PostgreSQL, test restores, centralize logs, add error monitoring, and rotate secrets through the deployment platform.

## Honest limitations

- Membership addition expects an existing Django user; there is no invitation, email delivery, password reset, or SSO flow.
- Search uses portable `icontains`, not PostgreSQL full-text ranking; live metric aggregates are not cached.
- Attachments, rich text, collision-aware simultaneous editing, and outbound email/webhook notifications are intentionally out of scope.
- The audit log covers assignment, priority, and status as required, but it is not cryptographically tamper-evident.
- SLA time is deliberately calendar time; business-hour calendars, holidays, and per-organization targets are not implemented.
- Docker Compose is a single-host developer/deployment baseline, not an orchestrated high-availability platform.

## Initialize Git (no push)

This project was created inside a broader workspace, so initialize it independently when ready:

```bash
cd /Users/peto/Projects/SupportFlow
git init
git add .
git status
git commit -m "$(cat <<'EOF'
Build SupportFlow multi-tenant support desk portfolio app.

EOF
)"
```

No remote is configured and nothing is pushed automatically.

