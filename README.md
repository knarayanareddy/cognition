# Cognitive Load Balancer (cognition)

A hackathon MVP that combines Google Calendar signals, scoring, interventions, a Miro write-back interface, and a Next.js dashboard.

**Status:** demo/MVP. Authentication is a development placeholder in several routers (a fixed user id), OAuth state and settings are in memory, and the Miro client records cards in process memory. Do not expose this API publicly without adding real sessions and persistence.

## Structure

- `backend/` — FastAPI app (`app/main.py`), SQLAlchemy models, routers under `/api/v1`, scoring/signal/Miro services, `schema.sql`, `demo_test.py`.
- `frontend/` — Next.js 16 / React 19 dashboard and pages (`/`, `/interventions`, `/privacy`, `/scenarios`, `/team`).
- `.kiro/` — specs and steering documents for the project.
- `Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` — non-root container builds for backend, frontend, and Postgres.

## Local development

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs` (disabled in production).

### Frontend

```bash
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Open `http://localhost:3000`. `NEXT_PUBLIC_API_URL` is embedded at build time.

### Docker Compose

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD and a 32+ character APP_SECRET_KEY in .env
docker compose up --build
```

Ports bind to `127.0.0.1` only. Compose requires `POSTGRES_PASSWORD` and `APP_SECRET_KEY`.

## Configuration

| Variable | Notes |
|---|---|
| `APP_ENV` | `development` or `production`. Production rejects weak `APP_SECRET_KEY`, default DB password, and non-HTTPS `FRONTEND_URL`. |
| `APP_SECRET_KEY` | 32+ characters; required in production. |
| `DATABASE_URL` | Postgres URL. |
| `FRONTEND_URL` | Allowed CORS origin. |
| `NEXT_PUBLIC_API_URL` | Browser API base URL (build-time for the frontend). |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` / `GOOGLE_REDIRECT_URI` | Google Calendar OAuth. `/auth/google/init` returns 503 when unset. |
| `MIRO_BOARD_URL` | Board link used in responses. |

## Security notes

- Production config fails closed on weak secrets/default DB password; `/docs` and `/redoc` are disabled in production.
- OAuth states are single-use, expire after 10 minutes, and are pruned. The callback does not return the Google access token in JSON.
- Config updates are bounded and validated (time format, weekdays, timezone, ranges).
- Security headers are set by both backend middleware and Next.js config; API CORS allows only `FRONTEND_URL` with explicit methods/headers.
- `python-jose` was removed because it was unused.
- Remaining limitation: per-user auth is still a fixed placeholder id; replace it with real session/JWT auth before production. Health checks report DB availability and whether optional integrations are configured.

## Tests and CI

```bash
# Backend (from backend/)
python -m unittest discover -s tests -v

# Frontend (from frontend/)
npm run typecheck
npm run build
```

GitHub Actions (`.github/workflows/ci.yml`) runs backend compile/unit tests and frontend typecheck/build with SHA-pinned actions. Dependabot checks Actions, npm, and pip weekly.
