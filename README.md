# time to lock in

Personal-first task manager built with React (Vite), Flask, and PostgreSQL. Product wordmark: **time to lock in**.

## Features

- **Hashed authentication** — bcrypt password hashes, cookie sessions, `GET /api/me`, `POST /api/logout`
- **Personal tasks** — each user gets an implicit personal team at registration; team picker / privacy chrome is hidden until multi-user ships
- **CRUD** — create, edit, delete tasks with collaborator permission checks
- **Draft filters & sort** — change values in modals; commit on Apply; committed state syncs to the URL query string
- **Pagination** — `limit` / `offset` on list; dashboard **Load more**
- **Accessible dialogs** — shared Modal with Escape, focus trap, and `aria-modal`
- **Docker Compose** — frontend :5173, API :5001, Postgres :5431→5432

## Demo

Walkthrough of the **revamped Listline-mobile UI** (login → dashboard with brand mark, lime CTAs, filter pills, bottom nav):

[docs/media/demos/revamp-login-to-dashboard.webm](docs/media/demos/revamp-login-to-dashboard.webm)

### Screenshots

Login:

![Login](docs/media/demos/revamp-01-login.png)

Dashboard (mobile):

![Dashboard mobile](docs/media/demos/revamp-02-dashboard.png)

Filter pills — High active:

![High filter pill](docs/media/demos/revamp-03-pill-high-active.png)

Dashboard (desktop):

![Dashboard desktop](docs/media/demos/revamp-02b-dashboard-desktop.png)

## Quick start (Docker)

```bash
git clone https://github.com/alvasi/todolist.git
cd todolist
docker compose up --build
```

Open http://localhost:5173

Compose sets `SECRET_KEY=dev-secret-key` and `FLASK_ENV=development`. Outside development the API **refuses to start** without `SECRET_KEY`.

### Existing database volumes

Schema indexes are enabled in `react-with-flask/database_schema.sql`. For volumes created earlier, either:

```bash
docker compose down -v && docker compose up --build
```

or apply `react-with-flask/database_indexes_migration.sql` manually against the running DB.

## Local development (without Docker)

1. PostgreSQL with `DATABASE_URL` set (example: `postgresql://user:password@127.0.0.1:5432/todolist`)
2. Load `react-with-flask/database_schema.sql`
3. API:

```bash
cd react-with-flask/api
export DATABASE_URL=... SECRET_KEY=dev-secret-key FLASK_ENV=development FLASK_APP=app.api
pip install -r requirements.txt
flask run --host=127.0.0.1 --port=5001
```

4. Frontend:

```bash
cd react-with-flask
npm install
npm run dev
```

Vite proxies `/api` to `http://127.0.0.1:5001`.

## Application Architecture

Post-revamp layout: decomposed Flask blueprints, `AuthProvider` + cookie session (`/api/me`), personal-first tasks (UI hides team chrome). Same layered diagram style as before; content updated.

![Architecture Diagram](react-with-flask/src/assets/architecture.png)

| Layer | Location |
|-------|----------|
| React app | `react-with-flask/src/` — `AuthProvider`, `api/client`, hooks, pages |
| Flask API | `react-with-flask/api/app/` — blueprints `auth`, `tasks`, `teams` + `db` pool |
| Schema | `react-with-flask/database_schema.sql` |
| Diagram sources | [`docs/diagrams/`](docs/diagrams/) (PNG renderer + Mermaid sources) |

Team create/invite remains out of scope; the schema still supports teams for a later multi-user pass. Personal team is implicit — the UI does not surface team chrome.

## Database Design

![ERD](react-with-flask/src/assets/erd.png)

Personal-first path uses `users.personal_team_id` → personal `teams` row. Schema remains extensible for multi-user later.

## API (summary)

Base URL (dev): `http://localhost:5001`. Auth is **cookie session only** (no Bearer/JWT).

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| POST | `/api/register` | no | Creates user + personal team; sets `personal_team_id`; stores bcrypt hash |
| POST | `/api/login` | no | Verifies hash; upgrades legacy plaintext on success |
| GET | `/api/me` | yes | Current session user |
| POST | `/api/logout` | no | Clears session |
| GET | `/api/todos` | yes | Filters/sort + `limit` (default 20, max 100) + `offset`; returns `{ tasks, total, next_offset, limit, offset }` |
| POST | `/api/todos` | yes | Title required; enums validated; `team_id` optional (defaults to personal team); membership enforced |
| PATCH | `/api/todos/<id>` | yes | Requires edit/owner collaborator permission |
| DELETE | `/api/todos/<id>` | yes | Requires owner permission |
| GET | `/api/teams` | yes | Still available; UI does not surface team chrome |

Unauthenticated list/create/update/delete → **401**.

## Tests

```bash
cd react-with-flask/api && python3 -m pytest
cd react-with-flask && npm test
```

## Design notes

- Visual system follows the approved Listline-mobile mockups (brand mark, lime CTAs, pill filters, bottom nav, title-first cards).
- Ops scratch notes: `react-with-flask/OPS_NOTES.md`.

## Out of scope (for now)

- Team create / invite / collaborator management UI
- Enforcing `is_private` across collaborators
- JWT / Bearer auth
