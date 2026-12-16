# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `06c12f4` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a generated proof-of-concept for an axSpA diagnostic copilot, built as two apps in one repo: a FastAPI 0.115 backend (SQLAlchemy models, Alembic migrations, a services layer, and routers for auth/personas/model/worklist) backed by PostgreSQL in production and SQLite by default locally, and a Vite + React 19 SPA frontend whose approved screens currently run on seeded sample data rather than being wired to the backend. The backend ships mostly as typed stub routes per its own README, with real logic in app/services.py and app/routers/*; the frontend consumes a generated OpenAPI-typed client (src/api/client.ts, src/api/schema.ts) regenerated from the backend's OpenAPI document via the gen:api script.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Python 3.12 (matches backend/Dockerfile base image)
- Node.js with npm (for the Vite 6 / React 19 frontend)
- PostgreSQL 16 (required for running backend/pytest; see TESTING.md) — provided via docker-compose.yml for local use
- Docker and Docker Compose (optional, to run the bundled PostgreSQL and Redis services)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository and copy .env.example to .env, filling in any values it defines
2. (optional) Start local Postgres and Redis: docker compose up -d db redis-queue
3. Backend: cd backend && pip install -r requirements.txt
4. Backend: run the app once to apply Alembic migrations and seed demo data automatically (uvicorn app.main:app --reload — migrations and seeding run at startup via app/main.py's lifespan)
5. Frontend: cd frontend && npm install
6. Frontend: cd frontend && npm run dev to run the SPA against seeded sample data
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev | `cd backend && uvicorn app.main:app --reload` | Runs the FastAPI app locally (defaults to a local SQLite app.db unless DATABASE_URL is set); applies Alembic migrations and seeds demo users/invites on startup |
| frontend dev | `cd frontend && npm run dev` | Starts the Vite dev server for the SPA |
| frontend build | `cd frontend && npm run build` | Bundles the frontend for deployment (vite build; does not typecheck) |
| frontend preview | `cd frontend && npm run preview` | Serves the production build locally |
| regenerate API client | `cd frontend && npm run gen:api` | Exports the backend's OpenAPI spec and regenerates the typed frontend client (src/api/schema.ts) |
| local infra | `docker compose up -d db redis-queue` | Starts the PostgreSQL 16 and Redis 7 containers declared in docker-compose.yml |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend` | FastAPI service: app code, Alembic migrations, tests, Dockerfile |
| `backend/app` | Application package: main.py entrypoint, models.py (SQLAlchemy), schemas.py (Pydantic), services.py (business logic), routers/, auth.py, seed.py |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the DB schema |
| `backend/tests` | Pytest unit and integration tests |
| `backend/scripts` | Utility scripts: export_openapi.py (used by gen:api) and smoke.py |
| `frontend` | Vite + React 19 SPA: approved screens running on seeded sample data |
| `frontend/src` | App source: screens/, blocks/ (UI vocabulary), api/ (generated client+schema), lib/ (api, brand, ui helpers) |
| `frontend/e2e` | Playwright end-to-end specs |
| `.github` | CI/CD: deploy.yml builds the backend image, pushes to ECR, builds and deploys the frontend to AWS Amplify |
| `.quorq` | Quorq platform metadata (handoff.json, project-start.json) |
| `.devcontainer` | Dev container configuration for the project |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend: one router per architecture component (auth, model, personas, worklist), one route per endpoint declared in the approved API spec (app/main.py)
- Routers delegate to a shared services.py layer; routers themselves stay thin (parse request, call service, commit session)
- SQLAlchemy models use typed Mapped[...] columns, one class per entity in app/models.py
- Pydantic request/response schemas all inherit ApiModel (app/api_model.py) so JSON is camelCase on the wire while Python stays snake_case
- Database schema is owned by Alembic migrations (alembic/versions/), never SQLAlchemy create_all; the app runs migrations on startup
- Frontend screens live one-per-file under src/screens/, matching the approved design; shared UI/icon vocabulary lives in src/lib/ui.tsx and src/lib/icons.tsx
- Frontend API types are generated, not hand-written: src/api/schema.ts and openapi.json are produced by npm run gen:api and excluded from coverage
- Component tests sit beside the code they cover (e.g. *.test.tsx next to screens); Playwright specs live under e2e/
- Both backend (pytest.ini) and frontend (vitest/playwright configs) write JUnit XML to a fixed reports/junit/ path for the platform's test dashboard
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `cd backend && pytest` | Runs unit and integration tests; requires a PostgreSQL database (see TESTING.md) and writes reports/junit/pytest.xml |
| backend lint | `cd backend && ruff check .` | Lints the backend Python code |
| backend format check | `cd backend && ruff format .` | Formats the backend Python code per ruff.toml |
| frontend unit tests | `cd frontend && npm test` | Runs Vitest component tests (jsdom), with coverage and JUnit output |
| frontend lint | `cd frontend && npm run lint` | Runs ESLint over the frontend; this is the gate the platform runs during development |
| frontend typecheck | `cd frontend && npm run typecheck` | Runs tsc --noEmit (not run by npm run build) |
| frontend e2e install | `cd frontend && npm run test:e2e:install` | Installs the Chromium browser Playwright needs |
| frontend e2e | `cd frontend && npm run test:e2e` | Runs Playwright specs from e2e/; without E2E_BASE_URL it boots the backend (SQLite) and a built frontend preview locally |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails to start with an error about alembic.ini being missing | Ensure alembic.ini and the alembic/ directory are present beside backend/app (the Dockerfile copies both); app/main.py refuses to start without them |
| Frontend dev server calls are blocked by CORS | The backend allows http://localhost:5173 and http://127.0.0.1:5173 by default; for any other frontend origin set the ALLOWED_ORIGINS env var (comma separated) on the backend |
| pytest fails or behaves unexpectedly against the default SQLite database | Backend tests are designed to run against PostgreSQL (see TESTING.md); point DATABASE_URL at a Postgres instance, e.g. the one started by docker compose up -d db |
| npm run build succeeds but the app breaks or a deploy fails on type errors | npm run build does not typecheck; run npm run typecheck (tsc --noEmit) to catch issues before they surface in CI/deploy |
| npm run test:e2e fails to launch a browser | Run npm run test:e2e:install first to fetch the Chromium build Playwright needs |
| Frontend API types are out of date after a backend schema change | Run npm run gen:api from frontend/ to re-export the backend's OpenAPI spec and regenerate src/api/schema.ts |
<!-- sdlc:auto:end troubleshooting -->
