# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `cd3c7c8` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a Quorq-generated proof-of-concept for an axSpA 'diagnostic odyssey copilot'. The repository holds two applications: a Vite + React 19 single-page frontend (src/screens one module per approved UI screen, calling the backend through a generated OpenAPI client) and a FastAPI 0.115 backend (SQLAlchemy models, Alembic-migrated schema, defaulting to a local SQLite file but pointed at PostgreSQL 16 via DATABASE_URL in real deployments). The backend exposes persona, intake, case-summary, worklist, model-training and auth/session routes under one router per domain area, applies its Alembic migrations and seeds demo data on startup, and the frontend currently runs against seeded sample data rather than being fully wired to every live endpoint.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for frontend tooling: Vite 6, React 19, TypeScript 5.6)
- Python 3.12 (matches backend/Dockerfile base image)
- pip
- Docker and docker-compose (optional, for running PostgreSQL and Redis locally)
- PostgreSQL 16 (only needed if not using the default SQLite database, and required for the backend test suite per TESTING.md)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy .env.example to .env and fill in any values it defines for your environment.
3. cd backend && pip install -r requirements.txt
4. (Optional) docker-compose up -d db redis-queue — starts a local PostgreSQL 16 and Redis if you want to run against Postgres instead of the SQLite default.
5. (Optional) set DATABASE_URL to point at that PostgreSQL instance instead of the default sqlite:///./app.db.
6. Start the backend: uvicorn app.main:app --reload — this runs Alembic migrations and seeds initial data on startup via the app's lifespan hook.
7. In a second terminal: cd frontend && npm install
8. Start the frontend: npm run dev
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev server | `cd backend && uvicorn app.main:app --reload` | Runs the FastAPI app; applies Alembic migrations and seeds demo users/personas on startup, then serves the API (default http://localhost:8000). |
| frontend dev server | `cd frontend && npm run dev` | Starts the Vite dev server for the React SPA (default http://localhost:5173). |
| frontend build | `cd frontend && npm run build` | Bundles the frontend with Vite. Note: this does not typecheck the code. |
| frontend preview | `cd frontend && npm run preview` | Serves the production build locally for manual checking. |
| generate API client | `cd frontend && npm run gen:api` | Exports the backend's OpenAPI schema and regenerates the typed frontend API client (src/api/schema.ts) from it. |
| compose infra | `docker-compose up -d` | Starts local PostgreSQL 16 and Redis containers defined in docker-compose.yml, for use instead of the backend's default SQLite database. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/app` | FastAPI application: entrypoint (main.py), SQLAlchemy models, Pydantic schemas, routers (auth, personas, model, worklist), services/business logic, auth, database setup, seed data, and bundled sample FHIR/claims/training data under app/data. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts that define the database schema; applied automatically on backend startup. |
| `backend/tests` | Pytest suite split into unit/ and integration/ tests, one file per user story/feature (e.g. test_us017_worklist.py). |
| `backend/scripts` | Utility scripts: exporting the OpenAPI schema and a smoke-test script. |
| `frontend/src` | React application source: screens/ (one per approved UI screen), blocks/ (reusable composed UI blocks), lib/ (api client wiring, brand tokens, icons, navigation helpers), api/ (generated OpenAPI client and schema), App.tsx (route table and nav shell), main.tsx (entry point). |
| `frontend/e2e` | Playwright end-to-end specs and support helpers, run against either a locally built app or a deployed URL (E2E_BASE_URL). |
| `.devcontainer` | VS Code devcontainer configuration for a consistent development environment. |
| `.github` | GitHub Actions workflow(s), including the deploy.yml pipeline that builds/pushes the backend image and deploys the frontend to AWS Amplify via OIDC. |
| `.quorq` | Quorq platform metadata for this project (handoff and project-start records). |
| `docker-compose.yml` | Local PostgreSQL 16 and Redis services for development, as an alternative to the backend's default SQLite database. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend request/response models are all Pydantic 'ApiModel' subclasses (app/api_model.py) that serialize to camelCase JSON, even though internal Python/DB fields are snake_case.
- One FastAPI router per architecture component/domain area (auth, personas, model, worklist), included from app/main.py; routes were originally generated as typed stubs and are implemented incrementally.
- Database schema is managed exclusively through Alembic migrations in backend/alembic/versions (never SQLAlchemy create_all); the app runs 'alembic upgrade head' automatically at startup.
- One SQLAlchemy model class per entity in the approved data model (backend/app/models.py), with explicit nullable timestamp/foreign-key fields documenting business rules in comments.
- Backend tests are split into tests/unit and tests/integration, with user-story-numbered filenames (e.g. test_us018_case_summary.py) traceable to acceptance criteria.
- Frontend screens live one-per-file under src/screens/, each paired with a co-located *.test.tsx component test; shared UI primitives/icons live in src/lib/ui.tsx and src/lib/icons.tsx; brand tokens are in src/lib/brand.ts and index.css.
- The frontend API client (src/api/client.ts, src/api/schema.ts) is generated from the backend's OpenAPI document via 'npm run gen:api' and should not be hand-edited.
- JUnit XML test reports are written to fixed reports/junit/ paths (pytest, Vitest, Playwright) for the platform's test-reporting dashboard.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `cd backend && pytest` | Runs the pytest suite (unit + integration); per TESTING.md this requires a PostgreSQL database rather than the default SQLite. Writes a JUnit report to reports/junit/pytest.xml. |
| backend lint | `cd backend && ruff check .` | Lints the backend codebase with Ruff. |
| backend format check | `cd backend && ruff format .` | Formats/checks formatting of backend code with Ruff. |
| frontend unit tests | `cd frontend && npm test` | Runs Vitest component tests located beside the components they cover; writes a JUnit report to reports/junit/vitest.xml. |
| frontend lint | `cd frontend && npm run lint` | Runs ESLint over the whole frontend app; this is the gate the platform runs during development. |
| frontend typecheck | `cd frontend && npm run typecheck` | Runs tsc --noEmit; not run by npm run build, so worth running separately. |
| frontend e2e tests | `cd frontend && npm run test:e2e:install && npm run test:e2e` | Installs the Chromium browser then runs Playwright acceptance specs from e2e/; without E2E_BASE_URL it boots the local backend and a built+previewed frontend automatically. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails immediately with an error about alembic.ini being missing. | Ensure alembic.ini and the alembic/ directory remain beside backend/app (they are copied into the Docker image and read by app/main.py's prepare_database() at startup). |
| Frontend calls to the backend are blocked by the browser with a CORS error. | Set the backend's ALLOWED_ORIGINS environment variable to a comma-separated list including the frontend's origin; in local dev the backend already allows http://localhost:5173 and http://127.0.0.1:5173 by default. |
| `npm run build` succeeds but the app has type errors. | Run `npm run typecheck` (tsc --noEmit) explicitly — the build script does not typecheck. |
| `pytest` fails or behaves unexpectedly against the default SQLite database. | Point DATABASE_URL at a PostgreSQL 16 instance (e.g. via docker-compose up -d db) as described in TESTING.md; the test suite expects PostgreSQL. |
| Playwright e2e tests time out waiting for servers. | Run `npm run test:e2e:install` first to fetch the Chromium browser, and ensure the backend's virtualenv is set up at backend/.venv, since playwright.config.ts boots `backend/.venv/bin/python -m uvicorn` directly when E2E_BASE_URL is not set. |
<!-- sdlc:auto:end troubleshooting -->
