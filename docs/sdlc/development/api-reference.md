# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| POST | /auth/login | login | `backend/app/auth.py:172` | — |
| POST | /auth/logout | logout | `backend/app/routers/auth.py:34` | — |
| GET | /auth/me | me | `backend/app/auth.py:180` | — |
| POST | /auth/redeem | redeem | `backend/app/routers/auth.py:24` | — |
| GET | /health | health | `backend/app/main.py:93` | Liveness probe, and the only route here that is not a stub. |
| POST | /model/train | train_model | `backend/app/routers/model.py:21` | — |
| GET | /personas | list_personas | `backend/app/routers/personas.py:51` | The synthetic demo personas (synth-hero-01..06) for the persona-pick screen. |
| POST | /personas/{id}/ingest | ingest_persona | `backend/app/routers/personas.py:57` | Enqueue the ingest-score pipeline over the persona's supplied FHIR bundle and claims. |
| GET | /personas/{id}/ingest-summary | get_ingest_summary | `backend/app/routers/personas.py:66` | — |
| GET | /personas/{id}/timeline | read_timeline | `backend/app/routers/personas.py:85` | The persona's records, claims and intake answers merged into one date-ordered |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- GET /personas/{id}/case-summary
- GET /personas/{id}/evidence/{evidence_id}/source
- GET /personas/{id}/intake
- GET /personas/{id}/odyssey-replay
- GET /personas/{id}/patient-update
- GET /personas/{id}/visit-prep
- GET /worklist
- POST /personas/{id}/decision
- POST /personas/{id}/intake/submit
- POST /personas/{id}/share
- POST /personas/{id}/workup-outcome
- PUT /personas/{id}/intake/{question_key}

**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `9dad842`
<!-- sdlc:auto:end source -->
