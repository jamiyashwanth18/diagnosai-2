# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `9dad842` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI 2 is a generated proof-of-concept (axSpA Diagnostic Odyssey Copilot) consisting of two independently runnable apps in one repo: a Vite + React 19 single-page frontend whose screens were design-approved and currently run on seeded sample data, and a FastAPI 0.115 backend backed by PostgreSQL 16 (SQLAlchemy models, Alembic migrations) that implements persona ingestion, a merged patient timeline, invite/session-based auth, and server-side model training/scoring with scikit-learn/XGBoost artifacts. The backend runs its Alembic migrations and seeds demo data on startup, defaults to a local SQLite file for easy local runs, and exposes a documented OpenAPI contract that the frontend's generated TypeScript client is built from.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for Vite 6 / React 19 / TypeScript 5.6 toolchain)
- npm
- Python 3.12
- pip
- Docker and Docker Compose (for the local PostgreSQL + Redis services in docker-compose.yml)
- PostgreSQL 16 (required to run backend pytest suite, per TESTING.md)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. cd backend && pip install -r requirements.txt
3. (Optional) From the repo root, run the Postgres/Redis containers if you need a real database instead of the SQLite default: docker-compose.yml defines 'db' (Postgres 16) and 'redis-queue' (Redis 7).
4. Start the backend: cd backend && uvicorn app.main:app --reload (runs Alembic migrations and seeds demo users/personas on startup; defaults to sqlite:///./app.db unless DATABASE_URL is set).
5. cd frontend && npm install
6. Start the frontend: npm run dev (defaults to calling the API at http://localhost:8000 unless VITE_API_BASE_URL is set).
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev | `cd backend && uvicorn app.main:app --reload` | Runs the FastAPI app, applying Alembic migrations and seeding demo data on startup. |
| frontend dev | `cd frontend && npm run dev` | Starts the Vite dev server for the SPA. |
| frontend build | `cd frontend && npm run build` | Bundles the frontend for deployment; does not run TypeScript type-checking. |
| frontend preview | `cd frontend && npm run preview` | Serves the production build locally. |
| frontend typecheck | `cd frontend && npm run typecheck` | Runs tsc --noEmit to catch type errors the build step skips. |
| gen:api | `cd frontend && npm run gen:api` | Regenerates the frontend OpenAPI client/schema from the backend's current OpenAPI document. |
| local services | `docker compose up -d` | Starts the Postgres and Redis containers defined in docker-compose.yml. |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/` | FastAPI service: app code, Alembic migrations, tests, scripts. |
| `backend/app/` | Application package: main entrypoint, database setup, models, schemas, services, auth, seed data, and routers. |
| `backend/app/routers/` | One router per architecture component (auth, model, personas) owning HTTP endpoints. |
| `backend/app/data/` | Seeded synthetic FHIR bundles, claims CSVs, and the labeled cohort CSV used for model training. |
| `backend/alembic/` | Alembic migration environment and versioned migration scripts that define the DB schema. |
| `backend/tests/` | Unit and integration tests (pytest), split into tests/unit and tests/integration. |
| `backend/scripts/` | Helper scripts: exporting the OpenAPI document and a smoke-test script. |
| `frontend/` | Vite + React 19 SPA implementing the approved screens. |
| `frontend/src/screens/` | One module per approved screen (Start, HealthStory, Intake, Worklist, CaseSummary, OdysseyReplay). |
| `frontend/src/blocks/` | Reusable composed UI block components (forms, tables, lists, pages) the screens are built from. |
| `frontend/src/api/` | Generated OpenAPI client and TypeScript schema (openapi.json, schema.ts, client.ts) plus sample test responses. |
| `frontend/src/lib/` | Shared utilities: API base URL/session-token handling, brand tokens, icons, navigation, UI primitives. |
| `frontend/e2e/` | Playwright end-to-end acceptance specs and support helpers. |
| `.github/workflows/` | CI/CD: deploy.yml builds/pushes the backend image and deploys the frontend build to AWS Amplify via OIDC. |
| `.quorq/` | Quorq AI SDLC platform metadata (handoff and project-start records). |
| `.devcontainer/` | VS Code devcontainer configuration for a consistent dev environment. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend request/response models are Pydantic 'ApiModel' subclasses (app/api_model.py) that serialize to camelCase JSON.
- One FastAPI router per approved architecture component (app/routers/), each declaring its own endpoints and error responses.
- Database schema is managed exclusively through Alembic migrations (alembic/versions/); the app never relies on create_all, and runs 'alembic upgrade head' automatically at startup.
- One SQLAlchemy model class per data entity (app/models.py), with relationships declared via SQLAlchemy 2.0 typed Mapped[] columns.
- Session/invite-based auth (app/routers/auth.py, services.py) is distinct from the legacy email/password login kept in app/auth.py for the test kit/smoke script.
- Unimplemented routes return a typed StubResponse rather than erroring, so the OpenAPI contract and service stay complete even before behaviour is implemented.
- Frontend: one module per approved screen under src/screens/, routed from the single nav shell/route table in App.tsx.
- Frontend component tests live beside the components they cover and run under Vitest with jsdom; Playwright e2e specs live separately under e2e/.
- The frontend API client (src/api/client.ts, schema.ts) is generated from the backend's OpenAPI document via 'npm run gen:api' and is not hand-edited.
- ESLint and Prettier conventions are enforced across the frontend; ruff enforces backend lint/format rules.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| frontend unit | `cd frontend && npm test` | Runs Vitest component tests under src/. |
| frontend e2e | `cd frontend && npm run test:e2e` | Runs Playwright acceptance tests from e2e/; requires 'npm run test:e2e:install' once to fetch the browser. |
| frontend lint | `cd frontend && npm run lint` | Runs ESLint over the whole frontend app; used as a gate. |
| frontend format check | `cd frontend && npm run format:check` | Checks Prettier formatting without writing changes. |
| backend tests | `cd backend && pytest` | Runs backend unit and integration tests; requires a PostgreSQL database (see TESTING.md). |
| backend lint | `cd backend && ruff check .` | Lints the backend codebase with ruff. |
| backend format check | `cd backend && ruff format .` | Formats/checks backend code style with ruff. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| `npm run build` succeeds but the app fails at runtime or in deployment type checks. | Run `npm run typecheck` (tsc --noEmit) locally; `build` intentionally skips type-checking per frontend/README.md. |
| `pytest` fails or can't connect to a database in backend/. | The test suite requires PostgreSQL rather than the SQLite dev default; set DATABASE_URL to a reachable Postgres instance (e.g. the one from docker-compose.yml) as described in TESTING.md. |
| Frontend calls to the backend are blocked by CORS in the browser. | Ensure the backend's ALLOWED_ORIGINS environment variable includes the frontend's origin; without it, only http://localhost:5173 and http://127.0.0.1:5173 are allowed by default (app/main.py). |
| Backend container reports unhealthy or fails to start. | Confirm alembic.ini and the alembic/ directory are present beside app/ (the Dockerfile copies both); the app refuses to start without them since it runs migrations on startup. |
| `npm run test:e2e` fails immediately with a missing browser error. | Run `npm run test:e2e:install` once to fetch the Chromium browser Playwright needs. |
<!-- sdlc:auto:end troubleshooting -->
