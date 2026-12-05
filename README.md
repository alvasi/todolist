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

End-to-end walkthrough of the post-revamp UI (register → empty state → create/edit → filter Apply + URL → logout → unauthenticated redirect):

| Recording | File |
|-----------|------|
| Full E2E (~48s) | [docs/media/demos/time-to-lock-in-e2e-demo.webm](docs/media/demos/time-to-lock-in-e2e-demo.webm) |
| Login → dashboard (short) | [docs/media/demos/revamp-login-to-dashboard.webm](docs/media/demos/revamp-login-to-dashboard.webm) |

### Screenshots

Login (wordmark **time to lock in**):

![Login](docs/media/demos/revamp-01-login.png)

Dashboard — empty and populated:

![Empty state](docs/media/demos/04-empty-state.png)

![Task created](docs/media/demos/05-task-created.png)

Filter pills / high priority active:

![Filter pills](docs/media/demos/revamp-03-pill-high-active.png)

![Filtered list](docs/media/demos/07-filtered.png)

Desktop layout:

![Desktop dashboard](docs/media/demos/revamp-02b-dashboard-desktop.png)

Unauthenticated `/dashboard` redirects to login:

![Unauth redirect](docs/media/demos/11-unauth-redirect.png)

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

## Architecture

| Layer | Location |
|-------|----------|
| React app | `react-with-flask/src/` — `AuthProvider`, `api/client`, hooks, pages |
| Flask API | `react-with-flask/api/app/` — blueprints `auth`, `tasks`, `teams` + `db` pool |
| Schema | `react-with-flask/database_schema.sql` |
| Diagram sources | [`docs/diagrams/`](docs/diagrams/) (`.mmd` Mermaid + `.svg` renders) |

Team create/invite remains out of scope; the schema still supports teams for a later multi-user pass. Personal team is implicit — the UI does not surface team chrome.

### System overview

```mermaid
flowchart TB
  subgraph Client["Browser — Vite React :5173"]
    AuthProvider["AuthProvider\n(/api/me bootstrap)"]
    Pages["Pages\nLogin · Register · Dashboard"]
    Hooks["Hooks\nuseTasks · api/client"]
    AuthProvider --> Pages
    Pages --> Hooks
  end

  subgraph API["Flask API :5001"]
    Factory["create_app()\napi.py"]
    AuthBP["auth blueprint\nregister · login · me · logout"]
    TasksBP["tasks blueprint\nCRUD · filter · sort · page"]
    TeamsBP["teams blueprint\nGET membership"]
    DB["db.py\npsycopg pool · bcrypt"]
    Factory --> AuthBP
    Factory --> TasksBP
    Factory --> TeamsBP
    AuthBP --> DB
    TasksBP --> DB
    TeamsBP --> DB
  end

  subgraph Data["PostgreSQL :5431→5432"]
    Schema["users · teams · team_members\ntasks · task_collaborators"]
  end

  Hooks -->|"cookie session\ncredentials: include"| Factory
  DB --> Schema
```

### Auth / session

Cookie session is the source of truth. `AuthProvider` bootstraps with `GET /api/me` and fails closed (no stale `localStorage` shell).

```mermaid
sequenceDiagram
  actor User
  participant UI as React AuthProvider
  participant API as Flask auth blueprint
  participant DB as PostgreSQL

  Note over UI: App load
  UI->>API: GET /api/me (session cookie)
  alt cookie valid
    API-->>UI: 200 { user }
    UI->>UI: setUser + cache display name
  else missing / expired
    API-->>UI: 401
    UI->>UI: clear user → /login
  end

  User->>UI: Register
  UI->>API: POST /api/register
  API->>DB: INSERT user (bcrypt hash)
  API->>DB: CREATE personal team + membership
  API->>DB: SET users.personal_team_id
  API-->>UI: 201 → redirect /login

  User->>UI: Login
  UI->>API: POST /api/login
  API->>DB: verify bcrypt (upgrade legacy plaintext)
  API->>API: session user_id set
  API-->>UI: 200 { user } + Set-Cookie
  UI->>UI: Navigate /dashboard

  User->>UI: Logout
  UI->>API: POST /api/logout
  API->>API: session.clear()
  API-->>UI: 200
  UI->>UI: clear user → /login
```

### Personal-first tasks

```mermaid
flowchart LR
  subgraph Register["On register"]
    U[User] --> PT[Personal team<br/>is_personal=true]
    PT --> TM[team_members<br/>role=owner]
    U --> PTID[users.personal_team_id]
    PT --> PTID
  end

  subgraph Create["On create task"]
    Req[POST /api/todos] --> Opt{team_id provided?}
    Opt -->|no| Default[Use personal_team_id]
    Opt -->|yes| Member{Caller is team member?}
    Member -->|no| F403[403]
    Member -->|yes| UseTeam[Use given team_id]
    Default --> Task[INSERT task + owner collaborator]
    UseTeam --> Task
  end

  subgraph UI["UI today"]
    Dash[Dashboard] --> Cards[Title-first cards]
    Dash --> Pills[Filter pills · URL query]
    Note[No team picker · no privacy chrome]
  end
```

### Frontend / API layout (post-decomposition)

```mermaid
flowchart TB
  subgraph FE["react-with-flask/src"]
    App["App.jsx\nRouter + ProtectedRoute"]
    AP["auth/AuthProvider.jsx"]
    Client["api/client.js"]
    UT["hooks/useTasks.js"]
    Login["pages/Login.jsx"]
    Reg["pages/Register.jsx"]
    Dash["pages/Dashboard.jsx"]
    Comp["components/\nModal · TaskCard · FilterPills\nBottomNav · BrandMark · …"]
    App --> AP
    App --> Login
    App --> Reg
    App --> Dash
    AP --> Client
    Dash --> UT
    UT --> Client
    Dash --> Comp
  end

  subgraph BE["react-with-flask/api/app"]
    Api["api.py — factory + CORS"]
    Auth["auth.py"]
    Sess["auth_session.py"]
    Tasks["tasks.py"]
    Teams["teams.py"]
    Db["db.py — pool + password helpers"]
    Api --> Auth
    Api --> Tasks
    Api --> Teams
    Auth --> Sess
    Auth --> Db
    Tasks --> Sess
    Tasks --> Db
    Teams --> Sess
    Teams --> Db
  end

  Client -->|"/api/* via Vite proxy"| Api
```

### Data model

Schema is still team-capable; product path is personal-first (`personal_team_id`, hidden team UI).

```mermaid
erDiagram
  users ||--o| teams : "personal_team_id"
  users ||--o{ teams : "created_by"
  users ||--o{ team_members : "membership"
  teams ||--o{ team_members : "has"
  teams ||--o{ tasks : "owns"
  users ||--o{ tasks : "created_by"
  tasks ||--o{ task_collaborators : "shared"
  users ||--o{ task_collaborators : "permission"

  users {
    uuid id PK
    varchar username UK
    varchar password_hash
    varchar alias
    uuid personal_team_id FK
  }

  teams {
    uuid id PK
    varchar team_name
    boolean is_personal
    uuid created_by_id FK
  }

  team_members {
    uuid id PK
    uuid team_id FK
    uuid user_id FK
    varchar team_role
  }

  tasks {
    uuid id PK
    varchar title
    date due_date
    varchar task_status
    varchar task_priority
    boolean is_private
    uuid team_id FK
    uuid created_by_id FK
  }

  task_collaborators {
    uuid id PK
    uuid task_id FK
    uuid user_id FK
    varchar permission
  }
```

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
