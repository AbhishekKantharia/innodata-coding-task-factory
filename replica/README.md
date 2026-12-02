# Full-Stack Replica — Coding Task Factory

A self-hosted, byte-for-byte functional replica of
<https://coding-task-factory.vercel.app/>: the same production frontend, the
same FastAPI backend, and the same SQLite-backed data set.

The backend in `replica/backend/` is the upstream application source (MIT
licensed, from the public
[`Ranjeet7680/AI-Powered-Coding-Challenge-Developer-Assessment-Platform`](https://github.com/Ranjeet7680/AI-Powered-Coding-Challenge-Developer-Assessment-Platform)
repository). It replaces the earlier pass-through proxy to the live site, so the
replica now works offline from its own database.

## Layout

```text
replica/
├── run.py                      # launcher (port 8001, SQLite next to the app)
└── backend/
    ├── requirements.txt        # FastAPI, SQLAlchemy, ReportLab, ...
    └── app/
        ├── main.py             # app factory, /api/health, /api/platform-stats
        ├── database.py         # SQLite/Postgres engine + auto migrations
        ├── models.py           # users, challenges, submissions, certificates, LMS ...
        ├── routers/            # auth, challenges, execution, LMS, videos, analytics ...
        └── services/           # seed catalogs (368 challenges, 596 videos), runner, PDF
```

The production UI lives in `frontend/` (`index.html` + `public/`). It calls
`/replica-api/*`, which is proxied to this API's `/api/*` routes in development
and on Vercel.

## Run locally

```bash
# 1. Backend (creates and seeds replica/backend/coding_task_factory.db on first boot)
python -m venv .venv-replica
.venv-replica\Scripts\activate          # Windows
pip install -r replica/backend/requirements.txt
python replica/run.py                   # http://127.0.0.1:8001/api/health

# 2. Frontend
cd frontend
npm ci
npm run dev                             # http://localhost:5173
```

`REPLICA_API_ORIGIN` can point the Vite proxy at another backend origin.

## Database

- Engine: SQLite by default (`replica/backend/coding_task_factory.db`); set
  `DATABASE_URL` to use PostgreSQL instead.
- Schema: created from `app/models.py`; idempotent column migrations run on boot.
- Seed (first boot, idempotent): 368 challenges, 3 assessments, 596 video
  lessons, 8 playlists, the five academy catalogs, and the demo account
  `developer@codingtaskfactory.io` / `Developer@2026!`.
- Reset: stop the API and delete `replica/backend/coding_task_factory.db`.
- Delete the file to start from a clean database.

The seeded challenge, video, assessment, course, playlist, and leaderboard
payloads were verified against the live API: byte sizes match and every record
is structurally identical apart from `created_at` timestamps.

## API surface

All routes are served under `/api` by `replica/run.py` and under `/replica-api`
by the Vercel function `api/replica.py`:

| Group | Routes |
| :--- | :--- |
| System | `/health`, `/platform-stats` |
| Auth | `/auth/register`, `/auth/login`, `/auth/me`, `/auth/onboarding`, `/auth/change-password`, `/auth/forgot-password` |
| Profile | `/user/profile` |
| Challenges | `/challenges`, `/challenges/stats`, `/challenges/{id}`, `/generate-challenge`, `/ai-copilot` |
| Execution | `/run-code`, `/submit-solution`, `/submissions`, `/submissions/{id}` |
| Assessments | `/assessments`, `/assessments/{id}`, `/assessments/{id}/complete` |
| Analytics | `/analytics`, `/leaderboard` |
| Credentials | `/certificates`, `/certificates/{id}/verify`, `/certificates/{id}/pdf` |
| Video library | `/videos`, `/videos/playlists`, `/videos/{id}`, `/videos/{id}/watch-context` |
| Academies | `/ml-course`, `/dl-course`, `/ds-course`, `/biz-course`, `/agentic-course` (+ lessons, quizzes, final exam, capstone, reviews, certificate, goodies) |

## Environment variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///replica/backend/coding_task_factory.db` | SQLAlchemy database URL. Set by `replica/run.py`. |
| `REPLICA_HOST` / `REPLICA_PORT` | `127.0.0.1` / `8001` | Bind address for `replica/run.py`. |
| `ALLOWED_ORIGINS` | localhost dev origins | CORS allow-list for the API. |
| `GEMINI_API_KEY` | unset | Optional live Gemini calls for the generator/copilot; deterministic offline fallbacks are used when unset. |

## Vercel deployment

`api/replica.py` exposes the vendored FastAPI app as a Vercel Python function.
It strips the `/replica-api` prefix before delegating to the `/api` routes.
`vercel.json` includes `replica/backend/**` in the function bundle. On Vercel
the default SQLite file lives in `/tmp` (ephemeral per instance); set
`DATABASE_URL` to a managed PostgreSQL URL for durable serverless data.
