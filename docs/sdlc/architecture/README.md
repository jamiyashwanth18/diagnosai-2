# Architecture

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Overview

### ARCH-OVERVIEW · approved · source: architecture:summary

DiagnosAI 2 is a synthetic-data-only PoC that ingests FHIR R4 bundles/claims for six axSpA personas, merges them with intake answers into a provenance-tagged timeline, and scores each patient via a rules engine + boosted-tree model + Claude radiology extraction into one risk tier with linked evidence.

Approved architecture v1. Three React 19 SPA surfaces (patient intake/health story, clinician worklist + case summary, side-by-side odyssey replay) call a FastAPI 0.115 backend over Bearer tokens. The ingest-score pipeline runs on a Redis-backed background worker to keep the UI responsive and the ingest-to-summary demo under 60 seconds. Runs entirely on AWS against synthetic-only data (no PHI); structured records/provenance live in PostgreSQL 16, raw bundles/imaging text/exports live in S3.

**Related:** ARCH-COMP-WEB, ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-COMP-DB, ARCH-COMP-QUEUE, ARCH-COMP-BLOB, ARCH-COMP-LLM

### ARCH-COMP-WEB · approved · source: architecture:component:web

React 19 single-page app serving all three user-facing surfaces: patient intake/health story, clinician worklist/case summary, and odyssey replay.

Component: web — React Web SPA (React 19). Serves one-question-per-screen patient intake and plain-language health story, a risk-sorted clinician worklist with one-page case summary and drill-down, and the side-by-side odyssey replay. Reads API base URL from VITE_API_BASE_URL; stores the opaque session token and sends it as Authorization: Bearer. Must never show a risk score or disease name on patient-facing surfaces (per NFR-006, referenced in architecture input but not present in the known requirement-key list).

**Related:** ARCH-COMP-API, ARCH-PATH-AUTH, ARCH-TECH-FRONTEND

### ARCH-COMP-API · approved · source: architecture:component:api

Single FastAPI service exposing the full JSON API and enqueueing pipeline jobs onto Redis.

Component: api — FastAPI Backend (FastAPI 0.115). Exposes invite/persona access and server-side opaque-token sessions, ingestion control, timeline, intake save/resume, risk results, evidence, case summary, clinician decisions, post-workup outcomes, sharing and replay data. Enqueues the pipeline onto Redis; hosts the ASAS/SPARTAN rules, model scoring and LLM calls as modules shared with the worker. Holds axSpA criteria, signal codes and tier thresholds in a separated condition configuration (per NFR-010, referenced in input but not in the known requirement-key list).

**Related:** ARCH-COMP-WEB, ARCH-COMP-WORKER, ARCH-COMP-DB, ARCH-COMP-QUEUE, ARCH-COMP-LLM, ARCH-API-SURFACE

### ARCH-COMP-WORKER · approved · source: architecture:component:worker

Background consumer of the Redis queue that runs the full per-persona ingest-score pipeline.

Component: worker — Pipeline Worker (FastAPI 0.115). Parses/stores FHIR and claims, builds the provenance-tagged timeline, runs ASAS/SPARTAN rules, scores the boosted-tree model, calls Claude over radiology report text, and assembles evidence plus the combined tier. Shares the same Python codebase and condition config as the API, so there is no language boundary between API and worker.

**Related:** ARCH-COMP-API, ARCH-COMP-DB, ARCH-COMP-QUEUE, ARCH-COMP-LLM, ARCH-COMP-BLOB, ARCH-PATH-INGEST

### ARCH-COMP-DB · approved · source: architecture:component:db

PostgreSQL 16 stores all structured domain data and provenance links, with raw FHIR JSON kept alongside normalized fields.

Component: db — PostgreSQL Database (PostgreSQL 16). Stores patients/personas, encounters, claims, lab/observation records, intake answers, timeline entries with provenance tags, evidence links with real foreign keys, criteria results, imaging findings, clinician decisions, workup outcomes, model artifacts metadata, sessions and invites. Keeps raw FHIR bundle JSON alongside normalized scored fields via JSONB.

**Related:** ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-DATA-MODEL, ARCH-TECH-DATABASE

### ARCH-COMP-QUEUE · approved · source: architecture:component:queue

Redis 7 message broker that decouples the ingest-score pipeline from HTTP requests.

Component: queue — Redis Queue (Redis 7, redis:7-alpine). Keeps the UI responsive by moving the multi-step ingest-score pipeline off the request path and keeps the demo run orderly.

**Related:** ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-PATH-INGEST

### ARCH-COMP-BLOB · approved · source: architecture:component:blob

S3 provides durable object storage for the supplied synthetic cohort data and shareable case/QR exports.

Component: blob — S3 Object Store (Amazon S3). Stores the supplied synthetic cohort (FHIR R4 bundles, claims files, imaging report text, notes) and shareable case/QR exports.

**Related:** ARCH-COMP-WORKER, ARCH-COMP-API

### ARCH-COMP-LLM · approved · source: architecture:component:llm

Anthropic Claude extracts cited sacroiliitis/erosion findings from synthetic radiology report text as evidence input to scoring.

Component: llm — Anthropic Claude API (hosted). Reads sacroiliitis/erosion detail (iliac-side-only sclerosis, erosions present/absent, bone marrow edema) out of synthetic radiology report text as cited evidence. When no API key is configured, scoring continues and the missing interpretation is reported, never treated as negative (per NFR-009, referenced in input but not in the known requirement-key list).

**Related:** ARCH-COMP-WORKER, ARCH-COMP-API, ARCH-PATH-TIERING

### ARCH-PATH-INGEST · approved · source: architecture:critical_path:ingest-to-summary-pipeline

End-to-end flow from an operator loading a persona to a ready case summary, required to complete in under 60 seconds per patient.

Critical path: Operator loads a persona; API enqueues a pipeline job; worker parses supported FHIR resources and claims (skipping and reporting unsupported ones), merges them with intake answers into a provenance-tagged timeline with visible gaps, runs ASAS/SPARTAN rules, scores the boosted-tree model, calls Claude over radiology text, assembles evidence and the combined tier, and persists a ready case summary — all under 60 seconds per patient.

**Related:** ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-COMP-QUEUE, ARCH-COMP-LLM, ARCH-PATH-TIERING

### ARCH-PATH-TIERING · approved · source: architecture:critical_path:combined-risk-tiering

Combines rules-engine and model outputs into one risk tier with guardrails, then lists source-linked evidence for and against each flag.

Critical path: the engine combines the rules result and model score into one tier, applies look-alike guardrails (counter-evidence keeps the tier below High) and the Insufficient-history floor (never shown as Low), and lists every flag's evidence for and against, each traceable to a source timeline entry.

**Related:** ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-COMP-LLM, ARCH-DATA-MODEL

### ARCH-PATH-AUTH · approved · source: architecture:critical_path:invite-or-persona-access-and-session-security

Invite links or persona picks resolve to an opaque server-side session token, sent as a Bearer token and revocable/expirable.

Critical path: a user opens a clinician invite link or picks a demo persona; the API resolves it to the intended view and issues an opaque session token returned in the response body. The SPA sends it as Authorization: Bearer on every call. Sessions expire after their validity window; sign-out revokes the token server-side; any stored password is bcrypt-hashed.

**Related:** ARCH-COMP-WEB, ARCH-COMP-API, ARCH-DATA-MODEL

### ARCH-DATA-MODEL · approved · source: architecture:entities

16-entity relational schema covering personas, source data, the provenance timeline, scoring results/evidence, clinician decisions, outcomes, and access control.

Entities: personas(id, cohort_code, display_name, is_synthetic, simulated_diagnosis_date, ingest_status, created_at); fhir_resources(id, persona_id, resource_type, resource_date, supported, raw_json, s3_key); claims(id, persona_id, claim_date, icd10_code, coded_description); intake_answers(id, persona_id, question_key, answer_value, answered_at); timeline_entries(id, persona_id, entry_date, provenance, description, source_resource_id, source_claim_id, source_intake_id); imaging_findings(id, persona_id, timeline_entry_id, findings, llm_available, cited_text); risk_results(id, persona_id, tier, one_line_reason, model_score, reachable_history_months, what_we_need, scored_at); criteria_results(id, risk_result_id, criterion_key, is_met, supporting_entry_ids); evidence_items(id, risk_result_id, direction, label, source_timeline_entry_id, is_conflicting_label); suggested_workup_items(id, risk_result_id, item_name, reasoning); clinician_decisions(id, persona_id, decision, reason, session_id, created_at); workup_outcomes(id, persona_id, outcome, details, patient_update_text, recorded_at); model_artifacts(id, version, s3_key, feature_list, trained_at); invites(id, persona_id, target_view, token_hash, is_share_link, expires_at); sessions(id, persona_id, role, token_hash, expires_at, revoked_at). Timeline entries and evidence items carry real foreign keys back to source resources/claims/intake answers for traceability.

**Related:** ARCH-COMP-DB, ARCH-PATH-INGEST, ARCH-PATH-TIERING

### ARCH-API-SURFACE · approved · source: architecture:endpoints

19 JSON endpoints covering auth/session, persona ingest, intake, scoring/evidence, clinician workflow, and patient-safe views.

Auth/session: POST /auth/redeem (redeem invite or demo persona pick, issue opaque token), POST /auth/logout (revoke session). Personas/ingest: GET /personas, POST /personas/{id}/ingest, GET /personas/{id}/ingest-summary, GET /personas/{id}/timeline. Intake: GET /personas/{id}/intake, PUT /personas/{id}/intake/{question_key}, POST /personas/{id}/intake/submit. Model: POST /model/train. Clinician views: GET /personas/{id}/case-summary, GET /personas/{id}/evidence/{evidence_id}/source, GET /worklist, POST /personas/{id}/decision, POST /personas/{id}/workup-outcome. Patient-safe views: GET /personas/{id}/visit-prep (no tier/score/disease name), GET /personas/{id}/patient-update (no risk score). Sharing/replay: POST /personas/{id}/share, GET /personas/{id}/odyssey-replay.

**Related:** ARCH-COMP-API, ARCH-PATH-INGEST, ARCH-PATH-TIERING, ARCH-PATH-AUTH

### ARCH-DEPLOY-TOPOLOGY · approved · source: architecture:deployment_nodes

Seven-node AWS deployment: CDN-hosted SPA, two ECS Fargate services, managed RDS Postgres, containerized Redis, S3, and the external Claude SaaS.

Nodes: spa-cdn (S3 static hosting + CloudFront, React 19 static build); api-service (ECS Fargate, Python 3.12 / FastAPI 0.115 / Uvicorn); worker-service (ECS Fargate, Python 3.12 / RQ worker); postgres (Amazon RDS for PostgreSQL 16); redis (redis:7-alpine container on ECS); s3-bucket (Amazon S3 object storage); claude-api (Anthropic Claude API, hosted SaaS, external).

**Related:** ARCH-COMP-WEB, ARCH-COMP-API, ARCH-COMP-WORKER, ARCH-COMP-DB, ARCH-COMP-QUEUE, ARCH-COMP-BLOB, ARCH-COMP-LLM, ARCH-TECH-CLOUD

### ARCH-TECH-FRONTEND · approved · source: architecture:technology_decision:frontend

React 19 chosen over Vue 3 and Angular to share timeline/evidence components across all three surfaces in one codebase.

Decision: React 19 for the frontend (alternatives considered: Vue 3, Angular). Rationale: one codebase delivers the mobile-web intake, clinician worklist/case summary, and animated odyssey replay, sharing timeline and evidence components between patient and clinician views. Reads VITE_API_BASE_URL and sends Authorization: Bearer on every call.

**Related:** ARCH-COMP-WEB

### ARCH-TECH-BACKEND · approved · source: architecture:technology_decision:backend

FastAPI 0.115 chosen over Flask and Django REST Framework to keep model training, rules, FHIR parsing and Claude calls in one Python service with no language boundary.

Decision: FastAPI 0.115 for the backend (alternatives considered: Flask, Django REST Framework). Rationale: all core work (boosted-tree training, ASAS/SPARTAN rules, FHIR R4 parsing, Claude calls) is Python and lives in one service serving the JSON the React screens need; the light tabular compute makes the under-60-second ingest-to-summary target comfortable.

**Related:** ARCH-COMP-API, ARCH-COMP-WORKER

### ARCH-TECH-DATABASE · approved · source: architecture:technology_decision:database

PostgreSQL 16 chosen over MySQL 8 and MongoDB for real foreign-key traceability plus JSONB storage of raw FHIR bundles.

Decision: PostgreSQL 16 for the database (alternatives considered: MySQL 8, MongoDB). Rationale: real foreign keys let every flag and timeline item trace back to the exact source record, claim or intake answer; JSONB stores raw FHIR bundles alongside normalized scored fields. No separate search or vector service needed for this PoC.

**Related:** ARCH-COMP-DB, ARCH-DATA-MODEL

### ARCH-TECH-CLOUD · approved · source: architecture:technology_decision:cloud

AWS chosen over Google Cloud and Azure to host all services on synthetic-only data, with no HIPAA/BAA needed yet.

Decision: AWS for cloud hosting (alternatives considered: Google Cloud, Azure). Rationale: one AWS account hosts the FastAPI service (ECS Fargate), PostgreSQL 16 (RDS), Redis (container) and S3 for bundles/exports on synthetic-only data; no HIPAA/BAA setup required now, with headroom to sign a BAA and meet SOC 2 in a later real-data phase.

**Related:** ARCH-DEPLOY-TOPOLOGY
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
