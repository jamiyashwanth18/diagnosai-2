# Architecture

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Overview

### ARCH-001 · approved · source: architecture:summary

DiagnosAI 2 is a PoC that ingests synthetic FHIR R4 bundles and claims for six axSpA personas, merges them with intake answers into a provenance-tagged timeline, and scores each patient with a combined rules engine, boosted-tree model and Claude-based radiology extraction into one risk tier with source-linked evidence.

Approved architecture, version 1. A React 19 SPA serves three surfaces (patient intake/health story, clinician worklist/case summary, side-by-side odyssey replay) talking to a FastAPI 0.115 backend over Bearer tokens. The multi-step ingest-score pipeline runs on a Redis-backed background worker so the UI stays responsive and the ingest-to-summary demo stays under 60 seconds. Everything runs on AWS against synthetic-only data with no PHI; structured records and provenance links live in PostgreSQL 16, raw bundles/imaging text/QR/case exports live in S3.

### ARCH-COMP-web · approved · source: architecture:component:web

Single React 19 codebase serves the patient intake/health story, clinician worklist/case summary, and odyssey replay surfaces.

Mobile-web/desktop SPA with one-question-per-screen patient intake and plain-language health story, risk-sorted clinician worklist with one-page case summary and drill-down, and side-by-side odyssey replay. Reads API base URL from VITE_API_BASE_URL, stores the opaque session token and sends it as Authorization: Bearer. Never shows a risk score or disease name on patient surfaces (NFR-006).

**Related:** NFR-006

### ARCH-COMP-api · approved · source: architecture:component:api

Single FastAPI 0.115 service exposing the full JSON API and enqueuing the pipeline to the worker via Redis.

Exposes invite/persona access and server-side opaque-token sessions, ingestion control, timeline, intake save/resume, risk results, evidence, case summary, clinician decisions, post-workup outcomes, sharing and replay data. Enqueues the pipeline onto Redis and hosts the ASAS/SPARTAN rules, model scoring and LLM calls as modules shared with the worker. Holds axSpA criteria, signal codes and tier thresholds in a separated condition configuration (NFR-010).

**Related:** NFR-010

### ARCH-COMP-worker · approved · source: architecture:component:worker

Background Redis-queue consumer that runs the per-persona ingest-score pipeline end to end.

Runs parse/store FHIR and claims, builds the provenance-tagged timeline, runs ASAS/SPARTAN rules, scores the boosted-tree model, calls Claude over radiology report text, and assembles evidence and the combined tier. Uses the same Python codebase and condition config as the API, so there is no language boundary.

**Related:** ARCH-COMP-api, ARCH-CP-ingest

### ARCH-COMP-db · approved · source: architecture:component:db

PostgreSQL 16 is the system of record for patients, encounters, claims, timeline, evidence, criteria, decisions and sessions.

Stores patients/personas, encounters, claims, lab/observation records, intake answers, timeline entries with provenance tags, evidence links with real foreign keys, criteria results, imaging findings, clinician decisions, workup outcomes, model artifacts metadata, sessions and invites. Keeps raw FHIR bundle JSON alongside normalized scored fields via JSONB.

**Related:** ARCH-DATA-001

### ARCH-COMP-queue · approved · source: architecture:component:queue

Redis 7 message broker decouples the ingest-score pipeline from HTTP requests.

Keeps the UI responsive and the demo run orderly by moving the multi-step ingest-score pipeline off the request path and onto the worker (redis:7-alpine container).

**Related:** ARCH-CP-ingest

### ARCH-COMP-blob · approved · source: architecture:component:blob

S3 holds the supplied synthetic cohort source files and shareable case/QR exports.

Durable object storage for the supplied synthetic cohort (FHIR R4 bundles, claims files, imaging report text, notes) and shareable case/QR exports.

### ARCH-COMP-llm · approved · source: architecture:component:llm

Claude reads sacroiliitis/erosion detail out of synthetic radiology report text as cited evidence.

Extracts iliac-side-only sclerosis, erosions present/absent, and bone marrow edema from radiology report text. When no API key is configured, scoring continues and the missing interpretation is reported, never treated as negative (NFR-009).

**Related:** NFR-009

### ARCH-CP-ingest · approved · source: architecture:critical_path:ingest-to-summary

End-to-end path from an operator loading a persona to a ready case summary, required to complete in under 60 seconds per patient.

Operator loads a persona; the API enqueues a pipeline job; the worker parses supported FHIR resources and claims (skipping and reporting unsupported ones), merges them with intake answers into a provenance-tagged timeline with visible gaps, runs ASAS/SPARTAN rules, scores the boosted-tree model, calls Claude over radiology text, assembles evidence and the combined tier, and persists a ready case summary — all under 60 seconds per patient.

**Related:** ARCH-COMP-api, ARCH-COMP-worker, ARCH-COMP-queue, ARCH-COMP-db, ARCH-COMP-blob, ARCH-COMP-llm

### ARCH-CP-tiering · approved · source: architecture:critical_path:combined-risk-tiering

Combines the rules result and model score into one tier with guardrails, producing fully source-linked evidence.

The engine combines the rules result and model score into one tier, applies look-alike guardrails (counter-evidence keeps the tier below High) and the Insufficient-history floor (never shown as Low), and lists every flag's evidence for and against, each traceable to a source timeline entry.

**Related:** ARCH-DATA-001

### ARCH-CP-session · approved · source: architecture:critical_path:invite-or-persona-access-and-session-security

Invite links and persona picks resolve to an opaque, server-side session token sent as a Bearer header on every call.

A user opens a clinician invite link or picks a demo persona; the API resolves it to the intended view and issues an opaque session token returned in the response body. The SPA sends it as Authorization: Bearer on every call. Sessions expire after their validity window and sign-out revokes the token server-side; any stored password is bcrypt-hashed.

**Related:** ARCH-DATA-001

### ARCH-DATA-001 · approved · source: architecture:entities

Relational data model covering personas, source data, timeline/evidence, scoring outputs, clinician actions and access control.

personas(id, cohort_code, display_name, is_synthetic, simulated_diagnosis_date, ingest_status, created_at); fhir_resources(id, persona_id, resource_type, resource_date, supported, raw_json, s3_key); claims(id, persona_id, claim_date, icd10_code, coded_description); intake_answers(id, persona_id, question_key, answer_value, answered_at); timeline_entries(id, persona_id, entry_date, provenance, description, source_resource_id, source_claim_id, source_intake_id); imaging_findings(id, persona_id, timeline_entry_id, findings, llm_available, cited_text); risk_results(id, persona_id, tier, one_line_reason, model_score, reachable_history_months, what_we_need, scored_at); criteria_results(id, risk_result_id, criterion_key, is_met, supporting_entry_ids); evidence_items(id, risk_result_id, direction, label, source_timeline_entry_id, is_conflicting_label); suggested_workup_items(id, risk_result_id, item_name, reasoning); clinician_decisions(id, persona_id, decision, reason, session_id, created_at); workup_outcomes(id, persona_id, outcome, details, patient_update_text, recorded_at); model_artifacts(id, version, s3_key, feature_list, trained_at); invites(id, persona_id, target_view, token_hash, is_share_link, expires_at); sessions(id, persona_id, role, token_hash, expires_at, revoked_at).

### ARCH-API-001 · approved · source: architecture:endpoints

JSON API surface covering auth/session, persona ingest, intake, scoring/evidence, clinician workflow, sharing and replay.

POST /auth/redeem — redeem invite/persona pick, create session, return opaque token. POST /auth/logout — revoke current session. GET /personas — list demo personas (synth-hero-01..06). POST /personas/{id}/ingest — enqueue ingest-score pipeline. GET /personas/{id}/ingest-summary — counts by resource type, skipped unsupported resources, record- vs claim-sourced entries. GET /personas/{id}/timeline — merged date-ordered timeline with provenance tags and visible gaps. GET /personas/{id}/intake — fetch questions with 'why we ask' text and saved answers, resumable. PUT /personas/{id}/intake/{question_key} — save one answer. POST /personas/{id}/intake/submit — finalize intake, tag answers 'You told us'. POST /model/train — train boosted-tree model on labeled synthetic cohort, produce tabular-only artifact. GET /personas/{id}/case-summary — tier, top evidence for/against with date and source, criteria met/missing, conflicting labels, suggested workup. GET /personas/{id}/evidence/{evidence_id}/source — drill-down to source timeline entry. GET /personas/{id}/visit-prep — patient-facing plain-language timeline story, patterns and questions, no tier/score/disease name. POST /personas/{id}/share — generate shareable link and QR code (no EHR inbox integration). GET /worklist — risk-sorted worklist with tier, one-line reason, reachable-history indicator; Insufficient history never shown as Low. POST /personas/{id}/decision — record clinician decision (agree/disagree/need more info) with reason, retained for tuning. POST /personas/{id}/workup-outcome — record post-workup outcome; negative outcome lowers tier and generates patient update. GET /personas/{id}/patient-update — plain non-alarming post-workup update, no risk score. GET /personas/{id}/odyssey-replay — real vs copilot journey, unconnected facts, lead time vs simulated diagnosis date.

**Related:** ARCH-COMP-api

### ARCH-DEPLOY-001 · approved · source: architecture:deployment_nodes

All-AWS deployment topology: static SPA on CloudFront/S3, API and worker on ECS Fargate, RDS Postgres, containerized Redis, S3, and the external Claude SaaS API.

spa-cdn: S3 static hosting + CloudFront serving the React 19 static build. api-service: ECS Fargate running Python 3.12 / FastAPI 0.115 / Uvicorn. worker-service: ECS Fargate running Python 3.12 / RQ worker (pipeline worker). postgres: Amazon RDS for PostgreSQL 16. redis: Redis container (redis:7-alpine) on ECS. s3-bucket: Amazon S3 object storage. claude-api: Anthropic Claude API, hosted SaaS.

**Related:** ARCH-COMP-web, ARCH-COMP-api, ARCH-COMP-worker, ARCH-COMP-db, ARCH-COMP-queue, ARCH-COMP-blob, ARCH-COMP-llm

### ARCH-TECH-frontend · approved · source: architecture:tech_decision:frontend

React 19 chosen over Vue 3 and Angular for a single shared codebase across all three surfaces.

One React 19 codebase delivers the one-question-per-screen mobile-web intake, the clinician worklist/case summary, and the animated odyssey replay, sharing timeline and evidence components between patient and clinician views. Reads VITE_API_BASE_URL and sends Authorization: Bearer on every call. Alternatives considered: Vue 3, Angular.

**Related:** ARCH-COMP-web

### ARCH-TECH-backend · approved · source: architecture:tech_decision:backend

FastAPI 0.115 chosen over Flask and Django REST Framework to keep model training, rules, FHIR parsing and Claude calls in one Python service.

Training the boosted-tree model, running the ASAS/SPARTAN rules, parsing FHIR R4 bundles and calling Claude all live in one FastAPI 0.115 service with no language boundary, serving the JSON the React screens need. The light tabular compute makes the under-60-second ingest-to-summary target comfortable. Alternatives considered: Flask, Django REST Framework.

**Related:** ARCH-COMP-api, ARCH-COMP-worker

### ARCH-TECH-database · approved · source: architecture:tech_decision:database

PostgreSQL 16 chosen over MySQL 8 and MongoDB for real foreign-key traceability plus JSONB for raw bundles.

Real foreign keys let every flag and timeline item trace back to the exact source record, claim or intake answer; JSONB stores raw FHIR bundles alongside normalized scored fields. No separate search or vector service is needed for this PoC. Alternatives considered: MySQL 8, MongoDB.

**Related:** ARCH-COMP-db, ARCH-DATA-001

### ARCH-TECH-cloud · approved · source: architecture:tech_decision:cloud

AWS chosen over Google Cloud and Azure to host all components on synthetic-only data, with headroom for a later real-data phase.

One AWS account hosts the FastAPI service (ECS Fargate), PostgreSQL 16 (RDS), Redis (container) and S3 for bundles and exports on synthetic-only data, with no HIPAA/BAA setup now and headroom to sign a BAA and meet SOC 2 in a later real-data phase. Alternatives considered: Google Cloud, Azure.

**Related:** ARCH-DEPLOY-001
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start building-blocks -->
## Building Block View

| ID | Name | Technology | Responsibility | Depends on |
|---|---|---|---|---|
| web | React Web SPA | React 19 | Serves three mobile-web/desktop surfaces: one-question-per-screen patient intake and plain-language health story, risk-sorted clinician worklist with one-page case summary and drill-down, and the side-by-side odyssey replay. Reads API base URL from VITE_API_BASE_URL, stores the opaque session token and sends it as Authorization: Bearer. Never shows a risk score or disease name on patient surfaces (NFR-006). | api |
| api | FastAPI Backend | FastAPI 0.115 | Single Python service exposing the JSON API: invite/persona access and server-side opaque-token sessions, ingestion control, timeline, intake save/resume, risk results, evidence, case summary, clinician decisions, post-workup outcomes, sharing and replay data. Enqueues the pipeline onto Redis and hosts the ASAS/SPARTAN rules, model scoring and LLM calls as modules shared with the worker. Holds axSpA criteria, signal codes and tier thresholds in a separated condition configuration (NFR-010). | db, queue, blob, llm |
| worker | Pipeline Worker | FastAPI 0.115 | Background consumer of the Redis queue that runs the multi-step pipeline per persona: parse/store FHIR and claims, build the provenance-tagged timeline, run the ASAS/SPARTAN rules, score the boosted-tree model, call Claude over radiology report text, and assemble evidence and the combined tier. Same Python codebase and condition config as the API so there is no language boundary. | db, queue, blob, llm |
| db | PostgreSQL Database | PostgreSQL 16 | Stores patients/personas, encounters, claims, lab/observation records, intake answers, timeline entries with provenance tags, evidence links with real foreign keys, criteria results, imaging findings, clinician decisions, workup outcomes, model artifacts metadata, sessions and invites. Keeps raw FHIR bundle JSON alongside normalized scored fields via JSONB. | — |
| queue | Redis Queue | Redis 7 (redis:7-alpine) | Message broker that decouples the ingest-score pipeline from HTTP requests so the UI stays responsive and the demo run is orderly. | — |
| blob | S3 Object Store | Amazon S3 | Durable object storage for the supplied synthetic cohort (FHIR R4 bundles, claims files, imaging report text, notes) and shareable case/QR exports. | — |
| llm | Anthropic Claude | Anthropic (Claude) API | Hosted language model that reads sacroiliitis/erosion detail (iliac-side-only sclerosis, erosions present/absent, bone marrow edema) out of synthetic radiology report text as cited evidence. When no key is configured, scoring continues and the missing interpretation is reported, never treated as negative (NFR-009). | — |

```mermaid
graph TD
  c_web["React Web SPA"]
  c_api["FastAPI Backend"]
  c_worker["Pipeline Worker"]
  c_db["PostgreSQL Database"]
  c_queue["Redis Queue"]
  c_blob["S3 Object Store"]
  c_llm["Anthropic Claude"]
  c_web --> c_api
  c_api --> c_db
  c_api --> c_queue
  c_api --> c_blob
  c_api --> c_llm
  c_worker --> c_db
  c_worker --> c_queue
  c_worker --> c_blob
  c_worker --> c_llm
```
<!-- sdlc:auto:end building-blocks -->

<!-- sdlc:auto:start runtime -->
## Runtime View

### Ingest-to-summary pipeline

Operator loads a persona; the API enqueues a pipeline job; the worker parses supported FHIR resources and claims (skipping and reporting unsupported ones), merges them with intake answers into a provenance-tagged timeline with visible gaps, runs ASAS/SPARTAN rules, scores the boosted-tree model, calls Claude over radiology text, assembles evidence and the combined tier, and persists a ready case summary — all under 60 seconds per patient.

- **Components:** api, queue, worker, db, blob, llm
- **Modules:** ingestion.fhir, ingestion.claims, timeline.merge, engine.rules, engine.model, engine.imaging_llm, engine.combine, condition.axspa_config
- **Key functions:** enqueue_pipeline(persona_id), parse_fhir_bundle(bundle_json) -> ParsedResources, parse_claims(claims_file) -> list[ClaimLine], build_timeline(persona_id) -> list[TimelineEntry], run_rules(persona_id, config) -> CriteriaResult, score_model(features) -> float, interpret_radiology(report_text) -> ImagingFindings, combine_tier(rules, model_score, evidence) -> RiskResult

```mermaid
sequenceDiagram
  participant OP as Operator
  participant API as FastAPI
  participant Q as Redis
  participant W as Worker
  participant S3 as S3
  participant DB as PostgreSQL
  participant LLM as Claude
  OP->>API: POST /personas/{id}/ingest
  API->>Q: enqueue pipeline job
  API-->>OP: 202 job accepted
  W->>Q: dequeue job
  W->>S3: read FHIR bundle and claims text
  W->>DB: store parsed resources, claims, skipped-report
  W->>DB: build provenance-tagged timeline with gaps
  W->>DB: run ASAS or SPARTAN rules, save criteria met and missing
  W->>W: score boosted-tree model
  W->>LLM: interpret radiology report text
  LLM-->>W: imaging findings with citations
  W->>DB: save evidence for and against, combined tier
  OP->>API: GET /personas/{id}/case-summary
  API->>DB: read case summary
  API-->>OP: tier, evidence, criteria
```

### Combined risk tiering with source-linked evidence

The engine combines the rules result and model score into one tier, applies look-alike guardrails (counter-evidence keeps the tier below High) and the Insufficient-history floor (never shown as Low), and lists every flag's evidence for and against, each traceable to a source timeline entry.

- **Components:** worker, db, llm
- **Modules:** engine.combine, engine.evidence, engine.insufficient, condition.axspa_config
- **Key functions:** assemble_evidence(persona_id) -> EvidenceSet, check_sufficiency(timeline) -> bool, apply_lookalike_guardrails(tier, counter_evidence) -> tier, combine_tier(rules, model_score, evidence) -> RiskResult

```mermaid
sequenceDiagram
  participant W as Worker
  participant CFG as axSpA Config
  participant DB as PostgreSQL
  W->>CFG: load criteria, codes, thresholds
  W->>DB: read timeline, rules result, model score, imaging findings
  W->>W: check reachable history sufficiency
  alt insufficient history
    W->>DB: tier = Insufficient history, save what-we-need list
  else sufficient
    W->>W: combine rules and model score
    W->>W: apply look-alike guardrails from counter-evidence
    W->>DB: save tier, evidence for and against with source links
  end
```

### Invite or persona access and session security

A user opens a clinician invite link or picks a demo persona; the API resolves it to the intended view and issues an opaque session token returned in the response body. The SPA sends it as Authorization: Bearer on every call. Sessions expire after their validity window and sign-out revokes the token server-side; any stored password is bcrypt-hashed.

- **Components:** web, api, db
- **Modules:** auth.sessions, auth.invites, auth.personas
- **Key functions:** redeem_invite(token) -> Session, pick_persona(persona_id) -> Session, issue_token(subject) -> opaque_token, validate_token(token) -> Session, revoke_token(token)

```mermaid
sequenceDiagram
  participant U as User
  participant SPA as React SPA
  participant API as FastAPI
  participant DB as PostgreSQL
  U->>SPA: open invite link or pick persona
  SPA->>API: POST /auth/redeem
  API->>DB: validate invite or persona, create session
  API-->>SPA: opaque token in body
  SPA->>SPA: store token
  SPA->>API: GET /case-summary with Authorization Bearer
  API->>DB: validate token, check expiry
  API-->>SPA: data
  U->>SPA: sign out
  SPA->>API: POST /auth/logout
  API->>DB: revoke session token
```
<!-- sdlc:auto:end runtime -->

<!-- sdlc:auto:start deployment-view -->
## Deployment View

| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| spa-cdn | S3 static hosting + CloudFront | React 19 static build | CDN edge cache | dev |
| api-service | ECS Fargate (FastAPI) | Python 3.12 / FastAPI 0.115 / Uvicorn | 1 task (PoC, no load testing per NFR-012) | dev |
| worker-service | ECS Fargate (pipeline worker) | Python 3.12 / RQ worker | 1 task | dev |
| postgres | Amazon RDS for PostgreSQL 16 | PostgreSQL 16 | single db.t-class instance | dev |
| redis | Redis container (redis:7-alpine) on ECS | Redis 7 | single container | dev |
| s3-bucket | Amazon S3 | Object storage | managed | dev |
| claude-api | Anthropic Claude API | Hosted SaaS | managed | dev |

| Source | Target | Protocol |
|---|---|---|
| spa-cdn | api-service | HTTPS |
| api-service | postgres | TCP/TLS |
| api-service | redis | TCP |
| api-service | s3-bucket | HTTPS |
| api-service | claude-api | HTTPS |
| worker-service | postgres | TCP/TLS |
| worker-service | redis | TCP |
| worker-service | s3-bucket | HTTPS |
| worker-service | claude-api | HTTPS |

```mermaid
graph LR
  n_spa_cdn["spa-cdn<br/>S3 static hosting + CloudFront"]
  n_api_service["api-service<br/>ECS Fargate (FastAPI)"]
  n_worker_service["worker-service<br/>ECS Fargate (pipeline worker)"]
  n_postgres["postgres<br/>Amazon RDS for PostgreSQL 16"]
  n_redis["redis<br/>Redis container (redis:7-alpine) on ECS"]
  n_s3_bucket["s3-bucket<br/>Amazon S3"]
  n_claude_api["claude-api<br/>Anthropic Claude API"]
  n_spa_cdn -->|"HTTPS"| n_api_service
  n_api_service -->|"TCP/TLS"| n_postgres
  n_api_service -->|"TCP"| n_redis
  n_api_service -->|"HTTPS"| n_s3_bucket
  n_api_service -->|"HTTPS"| n_claude_api
  n_worker_service -->|"TCP/TLS"| n_postgres
  n_worker_service -->|"TCP"| n_redis
  n_worker_service -->|"HTTPS"| n_s3_bucket
  n_worker_service -->|"HTTPS"| n_claude_api
```
<!-- sdlc:auto:end deployment-view -->

<!-- sdlc:auto:start decisions -->
## Architecture Decisions

| Layer | Choice | ADR |
|---|---|---|
| Frontend | React 19 | [ADR-0001](adr/frontend.md) |
| Backend | FastAPI 0.115 | [ADR-0002](adr/backend.md) |
| Database | PostgreSQL 16 | [ADR-0003](adr/database.md) |
| Cloud | AWS | [ADR-0004](adr/cloud.md) |
<!-- sdlc:auto:end decisions -->

<!-- sdlc:auto:start links -->
## Related Documents

- [Data Model](data-model.md)
- [API Specification](api/openapi.yaml)
- [Architecture Decision Records](adr/README.md)
<!-- sdlc:auto:end links -->
