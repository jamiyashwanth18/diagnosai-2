# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `352ab73` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a two-part, AI-SDLC-generated proof-of-concept for an axSpA diagnostic copilot: a Vite + React 19 single-page frontend with fully approved, built-out screens running on seeded sample data, and a FastAPI 0.115 backend that provides the data model, auth, persona/ingest, timeline, intake and model-training endpoints behind SQLAlchemy models and Alembic migrations. The backend defaults to a local SQLite file for zero-setup development but is designed for PostgreSQL 16 in deployment and testing, and ships with a Dockerfile, health check, and startup migration runner. The frontend talks to the backend through a generated OpenAPI client, with the real API URL baked in at build time.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for npm/Vite 6, React 19 toolchain)
- Python 3.12
- PostgreSQL 16 (required for backend pytest run and recommended for parity with deployment; SQLite is the local default)
- Docker and Docker Compose (optional, for docker-compose.yml's db/redis-queue services)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy .env.example to .env and fill in values as needed.
3. Backend: cd backend && pip install -r requirements.txt
4. Backend: run `uvicorn app.main:app --reload` (this runs Alembic migrations and seeds demo users on startup); defaults to a local SQLite file (app.db) unless DATABASE_URL is set.
5. Optional: `docker-compose up` at the repo root to start PostgreSQL and Redis containers if you want to point DATABASE_URL at Postgres instead of SQLite.
6. Frontend: cd frontend && npm install
7. Frontend: run `npm run dev` to start the Vite dev server (talks to http://localhost:8000 by default, or VITE_API_BASE_URL if set).
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev | `uvicorn app.main:app --reload` | Runs the FastAPI backend locally with auto-reload; applies Alembic migrations and seeds demo data on startup. |
| frontend dev | `npm run dev` | Starts the Vite dev server for the React SPA. |
| frontend build | `npm run build` | Bundles the frontend for production (does not typecheck). |
| frontend preview | `npm run preview` | Serves the production build locally. |
| frontend typecheck | `npm run typecheck` | Runs tsc --noEmit over the frontend source. |
| generate API client | `npm run gen:api` | Exports the backend's OpenAPI spec and regenerates the typed frontend API client (src/api/schema.ts) from it. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend` | FastAPI service: app code, Alembic migrations, tests, scripts, Dockerfile. |
| `backend/app` | Application code: entrypoint (main.py), DB setup, models, schemas, auth, routers, and services; seed data under app/data. |
| `backend/alembic` | Alembic migration environment and versioned schema migrations run automatically at startup. |
| `backend/tests` | Unit and integration pytest suites for auth, personas, ingest, timeline, intake and model training. |
| `backend/scripts` | Utility scripts, including exporting the OpenAPI spec and a smoke test. |
| `frontend` | Vite + React 19 single-page app: approved screens, API client, and tests. |
| `frontend/src` | Application source: screens, reusable UI blocks, lib helpers, and the generated API client. |
| `frontend/e2e` | Playwright end-to-end acceptance specs and support fixtures. |
| `.github/workflows` | CI/CD workflow(s), including the OIDC-based deploy pipeline to AWS ECR/Amplify. |
| `.devcontainer` | VS Code devcontainer configuration for a consistent development environment. |
| `.quorq` | Metadata used by the Quorq AI SDLC platform (project start/handoff state) for this generated project. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend request/response models are Pydantic ApiModel subclasses that serialize as camelCase JSON (app/api_model.py), one schema pair per entity.
- One FastAPI router per architecture component (auth, personas, model), each declaring its own error responses from app/errors.py.
- Unimplemented/generated routes return a typed StubResponse rather than raising, keeping the OpenAPI document complete before handlers exist.
- Database schema is owned entirely by Alembic migrations under backend/alembic/versions; SQLAlchemy's create_all is never used to evolve schema.
- Primary keys are string UUIDs (String(36)) across models.
- Frontend screens live one-per-file under src/screens/, matching the nav/route table in App.tsx.
- Frontend component tests sit beside the component they cover (e.g. Intake.tsx / Intake.test.tsx); Playwright specs live separately under e2e/.
- Code style is enforced via ruff (backend) and ESLint + Prettier (frontend).
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `pytest` | Runs backend unit and integration tests; requires a PostgreSQL connection (see TESTING.md) and writes a JUnit report to reports/junit/pytest.xml. |
| backend lint | `ruff check .` | Lints the backend codebase. |
| backend format check | `ruff format .` | Formats/checks formatting of backend code. |
| frontend unit tests | `npm run test` | Runs Vitest component tests under src/, with coverage and a JUnit report. |
| frontend e2e tests | `npm run test:e2e` | Runs Playwright acceptance specs from frontend/e2e; builds/boots the app locally unless E2E_BASE_URL is set. |
| frontend lint | `npm run lint` | Runs ESLint over the frontend app; used as a gate during development. |
| frontend format check | `npm run format:check` | Checks Prettier formatting across the frontend. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| `pytest` fails to connect to a database or tests error on Postgres-specific behavior. | Backend tests require PostgreSQL rather than the default SQLite; point DATABASE_URL at a Postgres instance (e.g. via `docker-compose up db`) as described in TESTING.md. |
| Frontend calls to the backend are blocked by the browser with a CORS error. | Set ALLOWED_ORIGINS (comma-separated) on the backend to include the frontend's origin; in local dev, http://localhost:5173 and http://127.0.0.1:5173 are allowed by default. |
| `npm run build` succeeds but the app later fails type checks or breaks in CI. | `npm run build` does not typecheck; run `npm run typecheck` (tsc --noEmit) separately and fix errors before relying on a production build. |
| `npm run test:e2e` can't reach the backend. | Without E2E_BASE_URL set, Playwright expects a Python virtualenv at backend/.venv and boots the backend itself on port 8000 plus a built/previewed frontend on port 4173; ensure backend/.venv has dependencies installed, or set E2E_BASE_URL to point at an already-running deployment. |
| Backend fails to start with an error about alembic.ini or migrations. | Ensure alembic.ini and the alembic/ directory are present beside app/ (the Dockerfile copies both); the app refuses to start without them since schema comes only from migrations. |
<!-- sdlc:auto:end troubleshooting -->
