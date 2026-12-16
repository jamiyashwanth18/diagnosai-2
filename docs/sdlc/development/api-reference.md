# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| POST | /auth/login | login | `backend/app/auth.py:172` | — |
| POST | /auth/logout | logout | `backend/app/routers/auth.py:34` | — |
| GET | /auth/me | me | `backend/app/auth.py:180` | — |
| POST | /auth/redeem | redeem | `backend/app/routers/auth.py:24` | — |
| GET | /health | health | `backend/app/main.py:94` | Liveness probe, and the only route here that is not a stub. |
| POST | /model/train | train_model | `backend/app/routers/model.py:21` | — |
| GET | /personas | list_personas | `backend/app/routers/personas.py:106` | The synthetic demo personas (synth-hero-01..06) for the persona-pick screen. |
| GET | /personas/{id}/case-summary | get_case_summary | `backend/app/routers/personas.py:197` | The clinician one-page summary of the persona's recognised ASAS/SPARTAN |
| GET | /personas/{id}/evidence/{evidence_id}/source | get_evidence_source | `backend/app/routers/personas.py:211` | — |
| POST | /personas/{id}/ingest | ingest_persona | `backend/app/routers/personas.py:112` | Enqueue the ingest-score pipeline over the persona's supplied FHIR bundle and claims. |
| GET | /personas/{id}/ingest-summary | get_ingest_summary | `backend/app/routers/personas.py:121` | — |
| GET | /personas/{id}/intake | get_intake | `backend/app/routers/personas.py:161` | The symptom intake questions, each with its answer options and 'why we ask' |
| POST | /personas/{id}/intake/submit | submit_intake | `backend/app/routers/personas.py:185` | Finalize the intake: add each saved answer to the timeline tagged 'You told us' |
| PUT | /personas/{id}/intake/{question_key} | save_intake_answer | `backend/app/routers/personas.py:171` | — |
| POST | /personas/{id}/share | share_persona | `backend/app/routers/personas.py:237` | Generate a shareable link and a QR code for the patient's prepared case |
| GET | /personas/{id}/timeline | read_timeline | `backend/app/routers/personas.py:140` | The persona's records, claims and intake answers merged into one date-ordered |
| GET | /personas/{id}/visit-prep | get_visit_prep | `backend/app/routers/personas.py:223` | The patient's visit-prep summary: a plain-language account of their timeline, |
| GET | /worklist | get_worklist | `backend/app/routers/worklist.py:30` | — |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- GET /personas/{id}/odyssey-replay
- GET /personas/{id}/patient-update
- POST /personas/{id}/decision
- POST /personas/{id}/workup-outcome

**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `371fd8a`
<!-- sdlc:auto:end source -->
