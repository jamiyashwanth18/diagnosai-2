# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| POST | /auth/login | login | `backend/app/auth.py:130` | — |
| GET | /auth/me | me | `backend/app/auth.py:138` | — |
| GET | /health | health | `backend/app/main.py:88` | Liveness probe, and the only route here that is not a stub. |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- GET /personas
- GET /personas/{id}/case-summary
- GET /personas/{id}/evidence/{evidence_id}/source
- GET /personas/{id}/ingest-summary
- GET /personas/{id}/intake
- GET /personas/{id}/odyssey-replay
- GET /personas/{id}/patient-update
- GET /personas/{id}/timeline
- GET /personas/{id}/visit-prep
- GET /worklist
- POST /auth/logout
- POST /auth/redeem
- POST /model/train
- POST /personas/{id}/decision
- POST /personas/{id}/ingest
- POST /personas/{id}/intake/submit
- POST /personas/{id}/share
- POST /personas/{id}/workup-outcome
- PUT /personas/{id}/intake/{question_key}

**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `304fe98`
<!-- sdlc:auto:end source -->
