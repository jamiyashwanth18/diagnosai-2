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
| GET | /personas | list_personas | `backend/app/routers/personas.py:98` | The synthetic demo personas (synth-hero-01..06) for the persona-pick screen. |
| GET | /personas/{id}/case-summary | get_case_summary | `backend/app/routers/personas.py:189` | The clinician one-page summary of the persona's recognised ASAS/SPARTAN |
| GET | /personas/{id}/evidence/{evidence_id}/source | get_evidence_source | `backend/app/routers/personas.py:203` | — |
| POST | /personas/{id}/ingest | ingest_persona | `backend/app/routers/personas.py:104` | Enqueue the ingest-score pipeline over the persona's supplied FHIR bundle and claims. |
| GET | /personas/{id}/ingest-summary | get_ingest_summary | `backend/app/routers/personas.py:113` | — |
| GET | /personas/{id}/intake | get_intake | `backend/app/routers/personas.py:153` | The symptom intake questions, each with its answer options and 'why we ask' |
| POST | /personas/{id}/intake/submit | submit_intake | `backend/app/routers/personas.py:177` | Finalize the intake: add each saved answer to the timeline tagged 'You told us' |
| PUT | /personas/{id}/intake/{question_key} | save_intake_answer | `backend/app/routers/personas.py:163` | — |
| GET | /personas/{id}/timeline | read_timeline | `backend/app/routers/personas.py:132` | The persona's records, claims and intake answers merged into one date-ordered |
| GET | /personas/{id}/visit-prep | get_visit_prep | `backend/app/routers/personas.py:215` | The patient's visit-prep summary: a plain-language account of their timeline, |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- GET /personas/{id}/odyssey-replay
- GET /personas/{id}/patient-update
- GET /worklist
- POST /personas/{id}/decision
- POST /personas/{id}/share
- POST /personas/{id}/workup-outcome

**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `0e13685`
<!-- sdlc:auto:end source -->
