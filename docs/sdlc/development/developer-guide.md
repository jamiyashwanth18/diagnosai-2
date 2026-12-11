# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `304fe98` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a generated, two-part repository for an axSpA diagnostic-copilot proof of concept. The `frontend/` is an approved React 19 + Vite single-page app (TypeScript, Tailwind v4, React Router, react-hook-form/zod) that currently runs entirely on seeded sample data and talks to the backend through a generated openapi-fetch client (`src/api/client.ts`/`schema.ts`). The `backend/` is a FastAPI 0.115 service backed by SQLAlchemy 2 and Alembic migrations, defaulting to a local SQLite file for easy startup but intended to run on PostgreSQL 16 in deployment; besides `/health` and a bcrypt/JWT-based `/auth/login` + `/auth/me`, every other route is a generated stub that returns a typed `not_implemented` placeholder so the API shape and OpenAPI doc exist before handlers are written. Redis appears in `docker-compose.yml` as a reserved architecture dependency alongside Postgres. The whole codebase is produced by the Quorq AI SDLC platform, which also runs the lint/test/coverage gates described below.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for npm/Vite 6, React 19, TypeScript 5.6 — frontend)
- Python 3.12 (matches backend/Dockerfile base image)
- pip
- Docker and Docker Compose (for the PostgreSQL 16 and Redis services in docker-compose.yml)
- Playwright browser binaries (installed via npm script, needed only for e2e tests)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy the example environment file: cp .env.example .env, and fill in any values it defines (DATABASE_URL, ALLOWED_ORIGINS, VITE_API_BASE_URL, VITE_API_PROJECT_ID, etc.) — use placeholders for any secret.
3. (Optional, for Postgres/Redis) Start the supporting services: docker compose up -d
4. Backend: cd backend && pip install -r requirements.txt
5. Backend: start the API (it runs Alembic migrations and seeds initial users on startup): uvicorn app.main:app --reload
6. Frontend: cd frontend && npm install
7. Frontend: start the dev server: npm run dev
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev server | `uvicorn app.main:app --reload` | Runs the FastAPI app from backend/, applying Alembic migrations and seeding users on startup (app/main.py lifespan). |
| frontend dev server | `npm run dev` | Starts the Vite dev server for the React SPA. |
| frontend build | `npm run build` | Bundles the app with Vite (does not typecheck). |
| frontend preview | `npm run preview` | Serves the production build locally. |
| docker services | `docker compose up -d` | Starts PostgreSQL 16 (db) and Redis (redis-queue) containers defined in docker-compose.yml. |
| generate API client | `npm run gen:api` | Exports the backend's OpenAPI spec and regenerates frontend/src/api/schema.ts from it; requires a backend virtualenv at backend/.venv. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/app` | FastAPI application: entrypoint (main.py), DB engine/session (database.py), SQLAlchemy models (models.py), Pydantic schemas (schemas.py), ApiModel base (api_model.py), auth (auth.py), seeding (seed.py), services (services.py), and routers/ for per-component route modules. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the database schema. |
| `backend/tests` | Pytest suite (unit/ and integration/) plus shared fixtures/helpers (conftest.py, helpers.py). |
| `backend/scripts` | Utility scripts: export_openapi.py (dumps the OpenAPI document) and smoke.py. |
| `frontend/src` | React application source: blocks/ (UI building blocks), api/ (generated client and schema), lib/ (api config, icons, navigation, ui helpers), main.tsx entrypoint. |
| `frontend/src/blocks` | Reusable page/UI components (auth forms, data tables/lists/forms, dashboard, list page, theming). |
| `frontend/src/api` | Generated OpenAPI client (client.ts, schema.ts) and test response fixtures (test-responses.ts). |
| `frontend/e2e` | Playwright end-to-end specs and support fixtures (e.g. admin.ts). |
| `.devcontainer` | VS Code/dev container configuration for a consistent dev environment. |
| `.quorq` | Platform metadata (handoff.json) used by the Quorq AI SDLC tooling. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend request/response models are Pydantic classes extending ApiModel, which serializes fields as camelCase JSON regardless of the snake_case Python attribute names.
- One FastAPI router per architecture component that owns endpoints, included into app/main.py; each declared route starts as a stub returning a typed StubResponse (status 'not_implemented') until implemented.
- Database schema is owned exclusively by Alembic migrations (backend/alembic/versions/); models.py must match them, and the app never uses create_all for schema changes.
- Backend session access is via the get_db() dependency, one SQLAlchemy Session per request, closed in a finally block.
- Frontend screens/blocks are written against a fixed component/icon vocabulary (src/lib/ui.tsx, src/lib/icons.tsx) and a shared theme/token layer (blocks/theme.ts, theme-values.ts, index.css).
- All frontend API calls go through the generated openapi-fetch client (src/api/client.ts) regenerated via npm run gen:api, never raw fetch.
- Session auth token is stored in localStorage and sent as a bearer token ahead of a shared project-id bearer baked in at build/deploy time (src/lib/api.ts).
- Linting/formatting is enforced per side: ESLint + Prettier (frontend, config in eslint.config.js/.prettierrc) and Ruff (backend, ruff.toml).
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend unit/integration tests | `pytest` | Runs backend/tests (unit/ and integration/); per TESTING.md this requires a PostgreSQL database, not the default SQLite. JUnit XML is written to backend/reports/junit/pytest.xml. |
| backend lint | `ruff check .` | Lints the backend Python code per backend/ruff.toml. |
| backend format check | `ruff format .` | Formats backend Python code with Ruff. |
| frontend unit tests | `npm run test` | Runs Vitest component tests under src/, with v8 coverage and a JUnit report at frontend/reports/junit/vitest.xml. |
| frontend lint | `npm run lint` | Runs ESLint across the frontend app; used as a gate in development. |
| frontend typecheck | `npm run typecheck` | Runs tsc --noEmit; not run by the build step, so type errors can exist in a working build. |
| frontend e2e | `npm run test:e2e` | Runs Playwright specs in frontend/e2e/ against a locally booted backend+frontend (or E2E_BASE_URL if set); run npm run test:e2e:install first to fetch the Chromium browser. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| pytest fails or can't connect to a database. | Point DATABASE_URL at a running PostgreSQL instance (e.g. via docker compose up -d) as described in TESTING.md; the default SQLite DATABASE_URL is for app development only. |
| Frontend calls to the backend are blocked by CORS. | Set ALLOWED_ORIGINS on the backend to the frontend's origin (comma-separated); in local dev the backend already allows http://localhost:5173 and http://127.0.0.1:5173 by default. |
| npm run gen:api fails to find a Python interpreter. | Create/activate a virtualenv at backend/.venv (or set the PYTHON env var to a valid interpreter) before running the script, since it shells into ../backend to run scripts.export_openapi. |
| Backend container/app fails on startup with an alembic.ini error. | Ensure alembic.ini and the alembic/ directory are present beside app/ (they are copied explicitly in backend/Dockerfile); the app refuses to start without them. |
| npm run build succeeds but the app breaks at runtime with a type-related bug. | Run npm run typecheck (tsc --noEmit) separately, since build does not typecheck and generated screens can pass the build while failing strict typing. |
<!-- sdlc:auto:end troubleshooting -->
