# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `1caf399` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a Quorq AI SDLC platform-generated repository for a 'Diagnostic Odyssey Copilot' (axSpA) proof of concept, containing two independently runnable applications. The frontend (frontend/) is a Vite + React 19 SPA with an approved set of screens (Start, HealthStory, Intake, Worklist, CaseSummary, OdysseyReplay) currently running on seeded sample data, using react-router-dom for routing, Tailwind for styling, and an openapi-fetch client generated from the backend's OpenAPI schema. The backend (backend/) is a FastAPI 0.115 service backed by SQLAlchemy models and Alembic migrations, defaulting to a local SQLite file for easy local startup but designed to run against PostgreSQL 16 in deployment and tests; it currently implements persona listing/ingestion, an invite/persona-pick 'redeem' auth flow, and a basic email/password login scaffold, alongside a health check endpoint.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for npm/Vite 6 / React 19 toolchain)
- Python 3.12
- pip
- PostgreSQL 16 (required for running backend tests; see TESTING.md)
- Docker (optional, for docker-compose services and the backend Dockerfile)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy .env.example to .env and fill in any required values (consult .env.example for the variable names actually used).
3. Backend: cd backend && pip install -r requirements.txt
4. Backend: run uvicorn app.main:app --reload to start the API (defaults to a local sqlite:///./app.db; migrations run automatically on startup).
5. Frontend: cd frontend && npm install
6. Frontend: run npm run dev to start the Vite dev server (defaults to calling the API at http://localhost:8000 unless VITE_API_BASE_URL is set).
7. Optional: docker-compose up to start a local PostgreSQL 16 (db) and Redis (redis-queue) if you point DATABASE_URL at the composed database.
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev | `uvicorn app.main:app --reload` | Runs the FastAPI backend locally with auto-reload, applying Alembic migrations and seeding on startup. |
| frontend dev | `npm run dev` | Starts the Vite dev server for the React SPA. |
| frontend build | `npm run build` | Bundles the frontend with Vite; does not typecheck. |
| frontend preview | `npm run preview` | Serves the production build locally. |
| frontend typecheck | `npm run typecheck` | Runs tsc --noEmit to typecheck the frontend. |
| gen:api | `npm run gen:api` | Regenerates frontend/src/api/openapi.json from the backend and the typed client in src/api/schema.ts via openapi-typescript. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend` | FastAPI service: app code, Alembic migrations, tests, Dockerfile, and scripts. |
| `backend/app` | Application package: main entrypoint, models, schemas, routers, auth, database setup, seeding and services. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the database schema. |
| `backend/tests` | Unit and integration tests (pytest) for auth, personas, and ingestion. |
| `backend/scripts` | Utility scripts, including OpenAPI export and a smoke test. |
| `frontend` | Vite + React SPA: source, end-to-end tests, and build configuration. |
| `frontend/src` | Application source: screens, reusable blocks/UI library, API client, and brand/theme tokens. |
| `frontend/e2e` | Playwright end-to-end acceptance tests and support fixtures. |
| `.github/workflows` | CI/CD workflow(s), including the deploy pipeline to AWS ECR/Amplify. |
| `.devcontainer` | Dev container configuration for a consistent local development environment. |
| `.quorq` | Platform metadata used by the Quorq AI SDLC tooling (handoff/project-start records). |
| `docker-compose.yml` | Local PostgreSQL and Redis services for development. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend request/response models are Pydantic 'ApiModel' subclasses that serialize to camelCase JSON (app/api_model.py), even though Python code uses snake_case.
- One FastAPI router per approved architecture component (e.g. routers/personas.py, routers/auth.py), included in app/main.py.
- Unimplemented endpoints return a typed StubResponse placeholder rather than failing, so the service and its OpenAPI spec stay complete during incremental implementation.
- Database schema changes go through Alembic migrations only; SQLAlchemy's create_all is never used to create/alter tables.
- The persona ingestion pipeline runs synchronously within the request handler, but still reports a 'queued' job-style response to match the polling contract.
- Frontend screens are one module per approved design screen under src/screens/, with shared layout/navigation in App.tsx and a shared UI/icon/theme vocabulary in src/lib and src/blocks.
- Frontend API calls go exclusively through the generated client in src/api/client.ts (from src/api/openapi.json), never raw fetch.
- Session/auth tokens on the frontend are stored in localStorage via helpers in src/lib/api.ts and sent as a bearer token ahead of the shared project bearer.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `pytest` | Runs backend unit and integration tests; requires a PostgreSQL database (see TESTING.md) and writes a JUnit report to backend/reports/junit/pytest.xml. |
| backend lint | `ruff check .` | Lints the backend Python code. |
| backend format | `ruff format .` | Formats the backend Python code. |
| frontend unit tests | `npm test` | Runs Vitest component tests (jsdom) located beside their components, with coverage and a JUnit report. |
| frontend lint | `npm run lint` | Runs ESLint over the frontend app; this gate must stay green. |
| frontend e2e install | `npm run test:e2e:install` | Installs the Chromium browser needed by Playwright. |
| frontend e2e tests | `npm run test:e2e` | Runs Playwright acceptance tests from e2e/; boots the backend and a built frontend locally unless E2E_BASE_URL is set. |
| frontend format check | `npm run format:check` | Checks Prettier formatting without writing changes. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails to start with an error about alembic.ini or the alembic/ directory being missing. | Ensure alembic.ini and the alembic/ folder are present alongside backend/app (they are required at startup to run migrations; the Dockerfile copies both into the image). |
| pytest run from backend/ cannot import app. | Run pytest from the backend/ directory so pytest.ini's pythonpath setting (.) applies, or ensure the backend package is on PYTHONPATH. |
| Backend tests fail or error connecting to a database. | Point DATABASE_URL at a running PostgreSQL 16 instance (e.g. via docker-compose up for the db service) as described in TESTING.md; the default SQLite file is for simple local running, not for the test suite. |
| Frontend cannot reach the backend API in the browser (CORS or network errors). | Run the backend locally (uvicorn on port 8000) and confirm ALLOWED_ORIGINS/VITE_API_BASE_URL align with the dev server; defaults cover http://localhost:5173 and http://localhost:8000 respectively. |
| npm run build succeeds but the app has type errors. | Run npm run typecheck (tsc --noEmit) separately, since the build step does not typecheck. |
| Playwright e2e tests fail to boot the backend. | Ensure backend/.venv exists with dependencies installed, since playwright.config.ts launches the backend via .venv/bin/python -m uvicorn when E2E_BASE_URL is not set. |
<!-- sdlc:auto:end troubleshooting -->
