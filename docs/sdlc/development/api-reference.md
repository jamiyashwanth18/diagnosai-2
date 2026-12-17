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
| GET | /personas | list_personas | `backend/app/routers/personas.py:137` | The synthetic demo personas (synth-hero-01..06) for the persona-pick screen. |
| GET | /personas/{id}/case-summary | get_case_summary | `backend/app/routers/personas.py:237` | The clinician one-page summary of the persona's recognised ASAS/SPARTAN |
| POST | /personas/{id}/decision | record_decision | `backend/app/routers/personas.py:335` | — |
| GET | /personas/{id}/evidence/{evidence_id}/source | get_evidence_source | `backend/app/routers/personas.py:265` | — |
| POST | /personas/{id}/ingest | ingest_persona | `backend/app/routers/personas.py:143` | Enqueue the ingest-score pipeline over the persona's supplied FHIR bundle and claims. |
| GET | /personas/{id}/ingest-summary | get_ingest_summary | `backend/app/routers/personas.py:152` | — |
| GET | /personas/{id}/intake | get_intake | `backend/app/routers/personas.py:201` | The symptom intake questions, each with its answer options and 'why we ask' |
| POST | /personas/{id}/intake/submit | submit_intake | `backend/app/routers/personas.py:225` | Finalize the intake: add each saved answer to the timeline tagged 'You told us' |
| PUT | /personas/{id}/intake/{question_key} | save_intake_answer | `backend/app/routers/personas.py:211` | — |
| GET | /personas/{id}/odyssey-replay | get_odyssey_replay | `backend/app/routers/personas.py:251` | — |
| GET | /personas/{id}/patient-update | get_patient_update | `backend/app/routers/personas.py:322` | — |
| POST | /personas/{id}/share | share_persona | `backend/app/routers/personas.py:291` | Generate a shareable link and a QR code for the patient's prepared case |
| GET | /personas/{id}/timeline | read_timeline | `backend/app/routers/personas.py:180` | The persona's records, claims and intake answers merged into one date-ordered |
| GET | /personas/{id}/visit-prep | get_visit_prep | `backend/app/routers/personas.py:277` | The patient's visit-prep summary: a plain-language account of their timeline, |
| POST | /personas/{id}/workup-outcome | record_workup_outcome | `backend/app/routers/personas.py:305` | — |
| GET | /worklist | get_worklist | `backend/app/routers/worklist.py:30` | — |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Code only:**

- GET /auth/me
- POST /auth/login
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `cd3c7c8`
<!-- sdlc:auto:end source -->
