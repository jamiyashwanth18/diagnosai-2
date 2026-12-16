# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `0e13685` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a generated proof-of-concept for a 'Diagnostic Odyssey Copilot' (axSpA) built by the Quorq AI SDLC platform. It is one repository holding two apps: a Vite + React 19 single-page frontend whose screens were reviewed and approved and currently run against seeded sample data, and a FastAPI backend that implements persona ingestion, intake, timeline, case-summary, evidence and model-training endpoints on top of SQLAlchemy models migrated with Alembic (SQLite by default, PostgreSQL 16 in deployment/tests). The frontend's typed API client is generated from the backend's OpenAPI document via openapi-typescript.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for Vite 6 / React 19 frontend tooling)
- Python 3.12 (matches backend/Dockerfile base image)
- pip
- Docker and Docker Compose (for the optional db/redis-queue services in docker-compose.yml)
- PostgreSQL 16 (required for backend tests per TESTING.md; local dev defaults to SQLite)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository
2. cd backend && pip install -r requirements.txt
3. (optional) docker-compose up -d to start the db and redis-queue containers defined in docker-compose.yml
4. cd frontend && npm install
5. Copy .env.example to .env and fill in values as needed for your environment
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev server | `cd backend && uvicorn app.main:app --reload` | Runs the FastAPI app; on startup it runs Alembic migrations to head and seeds initial data (app/seed.py). Defaults to a local SQLite database (app.db) unless DATABASE_URL is set. |
| frontend dev server | `cd frontend && npm run dev` | Starts the Vite dev server for the React SPA. |
| frontend build | `cd frontend && npm run build` | Bundles the app with Vite (no typechecking). |
| frontend preview | `cd frontend && npm run preview` | Serves the production build locally. |
| regenerate API client | `cd frontend && npm run gen:api` | Exports the backend's OpenAPI spec and regenerates the typed frontend API client/schema from it. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `frontend/` | Vite + React 19 SPA: approved screens, UI/brand library, and the generated OpenAPI-based API client. |
| `frontend/src/screens` | One module per approved screen (Start, HealthStory, Intake, Worklist, CaseSummary, OdysseyReplay). |
| `frontend/src/api` | Generated OpenAPI client, typed schema, and openapi.json spec consumed by the SPA. |
| `frontend/src/blocks` | Reusable composed page/form/table/list UI blocks. |
| `frontend/src/lib` | API base URL/session helpers, brand tokens, icons, navigation and UI primitives. |
| `frontend/e2e` | Playwright acceptance test specs and support helpers. |
| `backend/` | FastAPI service: routers, models, schemas, services, Alembic migrations, and tests. |
| `backend/app` | Application code: main.py entrypoint, database.py engine/session setup, models.py (SQLAlchemy), schemas.py (Pydantic), services.py (business logic), auth.py (login/session scaffold). |
| `backend/app/routers` | FastAPI routers: auth (redeem/logout), personas (ingest, timeline, intake, case-summary, visit-prep), model (training). |
| `backend/app/conditions` | Condition-specific configuration/rules (e.g. axspa.py) used by the rules engine. |
| `backend/app/data` | Seeded synthetic FHIR bundles, claims CSVs, and the model-training cohort CSV. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the DB schema. |
| `backend/tests` | Unit and integration pytest suites, plus shared fixtures/helpers. |
| `backend/scripts` | Utility scripts: export_openapi.py (spec export) and smoke.py. |
| `.github/workflows` | CI/CD: deploy.yml builds/pushes the backend image and deploys the frontend via AWS Amplify on push to main. |
| `.quorq` | Quorq platform metadata (handoff.json, project-start.json) for the generating SDLC platform. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Every API response model extends ApiModel (app/api_model.py), which serializes to camelCase JSON regardless of the Python snake_case field names.
- One FastAPI router per architecture component that owns endpoints (auth, personas, model), included in app/main.py.
- One SQLAlchemy model class per entity in models.py; the DB schema is produced only by Alembic migrations in alembic/versions/, never by create_all.
- The app runs Alembic migrations and seeding at FastAPI startup (lifespan), not at import time, so importing the app never opens a DB connection.
- Unimplemented generated routes return a typed StubResponse rather than raising, keeping the service startable and the OpenAPI document complete.
- Frontend: one module per approved screen under src/screens; shared UI vocabulary lives in src/lib/ui.tsx and src/lib/icons.tsx; brand tokens in src/lib/brand.ts and index.css.
- The frontend never calls fetch directly; all backend calls go through the generated client in src/api/client.ts.
- Vitest component tests sit beside the components they cover; Playwright e2e specs live under frontend/e2e/.
- Both frontend and backend test runs write JUnit XML to a fixed reports/junit/ folder for the platform's test dashboard.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `cd backend && pytest` | Runs unit and integration tests (see TESTING.md; integration tests require PostgreSQL, not the default SQLite). |
| backend lint | `cd backend && ruff check .` | Lints the backend Python code. |
| backend format check | `cd backend && ruff format .` | Formats/checks formatting of the backend Python code. |
| frontend unit tests | `cd frontend && npm test` | Runs Vitest component tests under src/. |
| frontend lint | `cd frontend && npm run lint` | Runs ESLint over the frontend app; used as a gate during development. |
| frontend typecheck | `cd frontend && npm run typecheck` | Runs tsc --noEmit (not run by npm run build). |
| frontend e2e | `cd frontend && npm run test:e2e` | Runs Playwright acceptance tests; boots the backend (from backend/.venv) and a built/previewed frontend locally unless E2E_BASE_URL is set. |
| install e2e browser | `cd frontend && npm run test:e2e:install` | Installs the Chromium browser Playwright needs before running e2e tests. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| `pytest` fails with an import error for `app` when run from the repo root | Run pytest from the backend/ directory; pytest.ini sets pythonpath = . relative to backend/ so `import app` resolves. |
| Backend integration tests fail or are skipped against SQLite | Point DATABASE_URL at a running PostgreSQL 16 instance (e.g. via docker-compose up -d db) as described in TESTING.md; the default SQLite is for quick local dev only. |
| Frontend requests are blocked by CORS when calling a non-default backend | Set the backend's ALLOWED_ORIGINS environment variable to a comma-separated list including the frontend's origin; otherwise only localhost:5173/127.0.0.1:5173 are allowed. |
| App fails to start with 'alembic.ini is missing beside app/' | Ensure alembic.ini and the alembic/ directory are present next to backend/app (the Dockerfile copies both); don't run the app with only app/ copied out. |
| Playwright e2e run fails to boot the backend | Create a virtualenv at backend/.venv with the backend's requirements installed (npm run test:e2e expects backend/.venv/bin/python to exist). |
| `npm run build` succeeds but the app breaks in a way tsc would have caught | Run npm run typecheck (tsc --noEmit) separately, since build does not typecheck. |
<!-- sdlc:auto:end troubleshooting -->
