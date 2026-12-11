# Product Requirements

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Summary

### REQ-STACK-001 · approved · source: requirements:technology-stack

Product owner approved a fixed technology stack for the PoC: Python backend, AWS hosting, Postgres storage, React frontend. Agents must design against exactly these, no substitutions.

Backend: FastAPI 0.115 -- keeps the rules engine, boosted-tree model and FHIR R4 ingestion in one Python service with no language boundary, serving JSON to React; comfortably meets the under-60s ingest-to-summary target. Cloud: AWS -- PoC runs on synthetic data with no PHI, so ordinary AWS services suffice now; AWS hosts FastAPI, PostgreSQL and S3 in one account and can later sign a BAA / meet SOC 2 without blocking that path. Database: PostgreSQL 16 -- stores structured, related data (patients, encounters, claims, labs, intake answers, evidence links, clinician decisions) with real foreign keys so every flag traces to its source record; JSON support retains raw FHIR bundles alongside normalized fields. Frontend: React 19 -- builds three surfaces (patient mobile intake, clinician worklist/case summary, animated odyssey replay) in one codebase, sharing timeline and evidence components.

### REQ-SERVICES-001 · approved · source: requirements:services

Three external/runtime services are approved: a hosted LLM for radiology text extraction, S3 for durable object storage, and Redis as a background job queue.

AI provider: Anthropic (Claude), SaaS, env ANTHROPIC_API_KEY -- reads sacroiliitis/erosion detail from synthetic radiology report text, the deciding signal in look-alike cases (e.g., iliac-side-only sclerosis, no erosions); chosen for strong clinical text extraction with cited reasoning. File storage: Amazon S3, SaaS, env AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_REGION / S3_BUCKET -- durable storage for supplied synthetic cohort (FHIR bundles, claims, imaging text, notes) and shareable case/QR exports. Queue: Redis (container redis:7-alpine) -- runs the multi-step ingest -> rules -> model -> LLM pipeline in the background so the UI stays responsive and the ingest-to-summary demo run is orderly. Required API keys/env vars: ANTHROPIC_API_KEY, AWS_ACCESS_KEY_ID, AWS_REGION, AWS_SECRET_ACCESS_KEY, REDIS_URL, S3_BUCKET.

### REQ-SCOPE-001 · approved · source: requirements:scope

Scope is a lightweight PoC covering synthetic-data ingestion, timeline, intake, risk engine, patient/clinician views and demo replay; a native mobile patient app is explicitly excluded.

Out of scope: native mobile patient app (responsive mobile-web only). In scope: synthetic FHIR R4 and claims ingestion into one patient timeline; provenance-tagged unified timeline (Record / Insurance claim / You told us); ~10-minute one-question-per-screen patient symptom intake; combined ASAS/SPARTAN rules + boosted-tree risk tiering; source-linked evidence for and against each flag; an Insufficient-history state that is never shown as Low; patient visit-prep summary (no risk score); clinician one-page case summary with risk tier and suggested workup; ASAS/SPARTAN criteria met/missing display; one-click drill-down from evidence to source; conflicting record labels surfaced on the case summary; invite-link or persona-pick access (not full identity management); server-side boosted-tree model trained on the supplied synthetic cohort; US coding standards (ICD-10, US claims, ASAS/SPARTAN referral rules); responsive mobile-web patient app.

### REQ-FEAT-ACCESS · approved · source: requirements:functional:Access & personas

Users enter a patient or clinician view via a clinician-issued invite link or by picking a demo persona; there is no payment/billing functionality anywhere.

Open a view by invite link or persona: a valid clinician-issued invite link opens the intended patient or clinician view for its persona; on a persona-pick screen a demo viewer can choose a synthetic persona to open the matching view, without full identity management. No payments or billing: the product contains no payment, billing or subscription features on any screen.

**Related:** REQ-NFR-004

### REQ-FEAT-INGESTION · approved · source: requirements:functional:Data ingestion

Supports loading a persona's synthetic FHIR R4 bundle and synthetic insurance claims, with per-type and per-source load confirmations.

Load synthetic FHIR records: parses and stores records, encounters, labs, medications, procedures, imaging reports and clinical notes from a supplied synthetic FHIR R4 bundle; unsupported resource types are skipped and reported without stopping the load; a confirmation shows counts loaded by type. Load synthetic claims: loads supplied synthetic insurance claims for a persona, storing each claim line with date, diagnosis code and coded description, confirming the number loaded. Ingestion summary by source: after a persona loads, shows a summary counting record-sourced and claim-sourced entries separately.

**Related:** REQ-NFR-008

### REQ-FEAT-TIMELINE · approved · source: requirements:functional:Unified timeline

Records, claims and intake answers merge into one date-ordered, provenance-tagged timeline, with visible gaps where history is unreachable, viewable by patients in plain language on mobile.

Merge into one tagged timeline: merges records, claims and intake answers into one date-ordered timeline; every entry carries exactly one provenance tag of Record, Insurance claim, or You told us, with date and plain description. Show gaps in history: where reachable records begin only partway through a persona's history, the earlier period shows as a visible gap rather than being left blank. Patient health story view: on a mobile-sized screen the patient sees the merged timeline in plain language with source tags; periods with no reachable records show as gaps with plain-language explanation.

**Related:** REQ-NFR-007

### REQ-FEAT-INTAKE · approved · source: requirements:functional:Symptom intake

A one-question-per-screen symptom intake with save/resume captures the inflammatory-back-pain pattern, NSAID response, family history and a body map, feeding the timeline as 'You told us'.

One question per screen: presents intake one question at a time with answer options, a short 'why we ask' explanation, and next/previous controls. Save and resume intake: saves each answer as the patient advances; a returning patient resumes at the first unanswered question with prior answers retained. Capture symptom pattern and body map: asks about morning stiffness duration, night pain, improvement with exercise, NSAID response, alternating buttock pain, family history (axSpA, uveitis, psoriasis, IBD) and pain location via body map; on submission confirms completion and adds each answer to the timeline tagged You told us.

**Related:** REQ-NFR-002, REQ-NFR-007

### REQ-FEAT-RISKENGINE · approved · source: requirements:functional:Risk engine

Combines ASAS/SPARTAN rules with a server-trained boosted-tree model and hosted-LLM imaging interpretation into a single, fully source-traceable risk tier, with a protected Insufficient-history state.

Apply ASAS/SPARTAN rules: evaluates referral rules, recording criteria met and missing, each met criterion linked to supporting timeline entries. Train and apply boosted-tree model: trains server-side on the supplied labeled synthetic cohort using tabular features, producing a model artifact that scores each ingested patient. Combine into one risk tier: merges rules result and model score into High, Moderate, Low or Insufficient history; counter-evidence prevents a High tier and is listed. Evidence for and against: lists top evidence for and against axSpA, each item naming its source timeline entry and date; every flag is traceable to a record, claim or intake answer. Insufficient history state: patients with too-short/sparse reachable history are marked Insufficient history, never Low, with a 'what we need' list. Interpret radiology report text: uses the hosted LLM to read sacroiliitis/erosion detail from synthetic radiology text, storing findings (iliac-side-only sclerosis, erosions presence/absence, bone marrow edema) as linked evidence; findings against axSpA appear in evidence-against.

**Related:** REQ-NFR-009, REQ-NFR-010, REQ-NFR-013, REQ-NFR-015

### REQ-FEAT-SUMMARY · approved · source: requirements:functional:Patient summary & sharing

Produces a plain-language, score-free patient visit-prep summary, shareable by link/QR to open the clinician case view, plus a calm post-workup update.

Visit-prep summary: plain-language timeline story, patterns worth raising, and suggested questions, with no risk tier, score or named likely disease anywhere. Share by link or QR: generates a shareable link and QR code; opening it loads the clinician case view for that persona, with no real EHR inbox or referral-network integration. Post-workup patient update: after a clinician records a post-workup outcome, the patient sees a plain, non-alarming update describing what was checked and ruled out, with no risk score shown.

**Related:** REQ-NFR-006

### REQ-FEAT-WORKLIST · approved · source: requirements:functional:Clinician worklist & case

Clinicians get a risk-sorted worklist and a one-page case summary with evidence, criteria, conflicting labels, an advisory workup, and the ability to record decisions and post-workup outcomes.

Risk-sorted worklist: lists patients sorted by risk status, each row with tier, one-line reason, and reachable-history indication; Insufficient-history patients are never shown as Low. One-page case summary: risk tier top card, top evidence for/against with dates and sources, ASAS/SPARTAN criteria met/missing. Drill down to source: selecting any evidence item opens its source timeline entry (date, description, provenance tag). Surface conflicting labels: calls out labels (e.g., fibromyalgia, anxiety) that may not fit the axSpA signal, with a plain explanatory note. Suggested workup: shows advisory-only workup (e.g., CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral) with reasoning, for non-Insufficient-history patients; performs no ordering, scheduling or billing. Capture clinician decision: records agree/disagree/need-more-info with a reason, saved and retained for later engine tuning. Post-workup outcome adjusts tier: a negative outcome is saved and lowers the risk tier.

**Related:** REQ-NFR-003

### REQ-FEAT-REPLAY · approved · source: requirements:functional:Demo replay

A side-by-side odyssey replay shows the real versus copilot journey with lead time, and must correctly handle all seven scripted cohort journeys including edge cases.

Odyssey replay with lead time: plays a side-by-side replay of the real journey versus the copilot journey for a persona, highlighting facts never connected and displaying the lead time by which the copilot would have flagged the patient earlier than the simulated diagnosis date. Handle seven scripted journeys: must correctly produce specified behaviour for strong-signal, weak/atypical, osteitis-condensans-ilii look-alike, fibromyalgia look-alike, side-door, insufficient-history, and post-workup-negative journeys.

### NFR-001 · approved · source: requirements:nfr:NFR-001

Performance: the full pipeline from ingest to a ready case summary must complete in under 60 seconds per patient during the demo.

Category: performance. Target: under 60 seconds per patient, for a single persona, from ingest through to a ready case summary.

**Related:** REQ-FEAT-RISKENGINE, REQ-FEAT-INGESTION

### NFR-002 · approved · source: requirements:nfr:NFR-002

Usability: the one-question-per-screen intake is designed to take about ten minutes; this is a design intent, not a load-tested criterion.

Category: usability. Target: about 10 minutes to complete the symptom intake.

**Related:** REQ-FEAT-INTAKE

### NFR-003 · approved · source: requirements:nfr:NFR-003

Usability: the clinician one-page case summary must be readable and actionable within a short visit, under two minutes.

Category: usability. Target: under 2 minutes for a clinician to read and act on the case summary.

**Related:** REQ-FEAT-WORKLIST

### NFR-004 · approved · source: requirements:nfr:NFR-004

Security: signed-in sessions expire after their validity period, and signing out ends access; protected views require re-entry via invite link or persona pick.

Category: security. A signed-in session expires once its validity period elapses, and signing out ends the session; in both cases protected views cannot be reached again without re-entering through an invite link or persona pick.

**Related:** REQ-FEAT-ACCESS

### NFR-005 · approved · source: requirements:nfr:NFR-005

Security: any stored password is kept only as a hash, never in readable form; placeholder credentials must display as <set-at-first-login>.

Category: security. Any account password the product stores is kept only as a hash and never in readable form, and any placeholder credential is shown as <set-at-first-login>.

**Related:** REQ-FEAT-ACCESS

### NFR-006 · approved · source: requirements:nfr:NFR-006

Compliance: the patient side never shows a risk tier, risk score or named likely disease, keeping the product within the clinician-facing FDA non-device CDS exemption.

Category: compliance. No risk tier, risk score or named likely disease appears anywhere on the patient side, keeping the product within the clinician-facing FDA non-device CDS exemption.

**Related:** REQ-FEAT-SUMMARY

### NFR-007 · approved · source: requirements:nfr:NFR-007

Compatibility: patient-facing screens (health story, intake, visit-prep summary, case sharing) must be responsive mobile-web, not a native app.

Category: compatibility. The patient health story, symptom intake, visit-prep summary and case sharing are presented as responsive mobile-web screens that read and work well on a mobile-sized layout, not as a native app.

**Related:** REQ-FEAT-TIMELINE, REQ-FEAT-INTAKE

### NFR-008 · approved · source: requirements:nfr:NFR-008

Privacy: ingested data contains no real patient identifiers, and the data is clearly marked synthetic wherever it is viewed.

Category: privacy. Ingested records contain no real patient identifiers and the data is clearly marked as synthetic wherever it is viewed.

**Related:** REQ-FEAT-INGESTION

### NFR-009 · approved · source: requirements:nfr:NFR-009

Availability: scoring still completes without a configured LLM key, reporting the missing imaging interpretation instead of treating it silently as negative.

Category: availability. If no language-model key is configured, scoring still completes using the remaining signals and the missing imaging interpretation is reported rather than silently treated as negative.

**Related:** REQ-FEAT-RISKENGINE

### NFR-010 · approved · source: requirements:nfr:NFR-010

Maintainability: axSpA criteria, signal codes and tier thresholds are kept as separated configuration from generic ingestion/timeline/UI code, so a future condition pack is a configuration job.

Category: maintainability. The axSpA criteria, signal codes and tier thresholds live in a separated condition configuration, distinct from the generic ingestion, timeline and interface code, so a future condition pack is a configuration job rather than a rebuild.

**Related:** REQ-FEAT-RISKENGINE

### NFR-011 · approved · source: requirements:nfr:NFR-011

Compliance (accepted risk): the PoC does not pursue production security certification (SOC 2, HITRUST); design must simply not block it later.

Category: compliance, accepted risk. The proof of concept does not pursue production security certification such as SOC 2 or HITRUST; the design must simply not block it later.

### NFR-012 · approved · source: requirements:nfr:NFR-012

Scalability (accepted risk): load testing, concurrency and throughput are explicitly out of scope and will not be tested for this PoC.

Category: scalability, accepted risk. Load testing, concurrent-user volumes and throughput are out of scope for this proof of concept and will not be tested.

### NFR-013 · approved · source: requirements:nfr:NFR-013

Maintainability (accepted risk): clinician decision feedback is stored for future tuning, but no automated retraining pipeline runs in the PoC.

Category: maintainability, accepted risk. Clinician decision feedback is stored for later engine tuning, but no automated retraining pipeline runs in the proof of concept.

**Related:** REQ-FEAT-WORKLIST

### NFR-014 · approved · source: requirements:nfr:NFR-014

Privacy (accepted risk): the product runs entirely on synthetic data with no real PHI, so it carries no HIPAA obligations in this phase.

Category: privacy, accepted risk. The product runs entirely on synthetic data with no real PHI, so it carries no HIPAA obligations and does not add PHI safeguards or a BAA setup for this phase.

**Related:** REQ-FEAT-INGESTION

### NFR-015 · approved · source: requirements:nfr:NFR-015

Compliance (accepted risk): clinical accuracy of the model is not validated in this PoC; synthetic results show mechanical function only.

Category: compliance, accepted risk. Model accuracy targets are out of scope; synthetic-data results show the system works mechanically but do not prove clinical accuracy, which is left to a later validation phase.

**Related:** REQ-FEAT-RISKENGINE
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start summary -->
**Requirements version:** v1  
**Delivery scope:** lightweight  
**Approved:** 2026-12-11

**Capabilities in scope:** Synthetic FHIR R4 and claims ingestion into one patient timeline, Provenance-tagged unified timeline (Record / Insurance claim / You told us), ~10-minute patient symptom intake, one question per screen, Combined ASAS/SPARTAN rules + boosted-tree risk tiering, Source-linked evidence for and against each flag, "Insufficient history" state that is never shown as Low, Patient visit-prep summary with patterns and questions, no risk score, Clinician one-page case summary with risk tier and suggested workup, ASAS/SPARTAN criteria met/missing display, One-click drill-down from evidence to its source timeline entry, Conflicting record labels surfaced on the case summary, Invite-link or persona-pick access to a patient or clinician view, Access by clinician invite link or demo persona pick, not full identity, Boosted-tree model trained server-side on the supplied synthetic cohort, US coding standards (ICD-10, US claims, ASAS/SPARTAN referral rules), Responsive mobile-web patient app, not a native iOS/Android app

**Approved technology stack:**

| Layer | Choice | Rationale |
|---|---|---|
| backend | FastAPI | The heart of this PoC is Python work: training a boosted-tree model from the supplied synthetic cohort, running the ASAS/SPARTAN rules engine, and calling a hosted LLM over radiology report text. FastAPI is Python, so the scoring engine, the ML model and the ingestion of FHIR R4 bundles all live in one service with no language boundary, and it serves the JSON the React screens need. The 'ingest to summary under 60 seconds' demo target is comfortable for this light tabular compute. |
| cloud | AWS | The PoC runs on synthetic data with no PHI, so you are free to use ordinary AWS services without a HIPAA/BAA setup. AWS hosts the FastAPI service, the PostgreSQL database and S3 for the FHIR bundles and imaging text in one account, and leaves room to grow toward the 'same pipes later accept real patient-authorized data' goal — AWS can sign a BAA and meet SOC 2 when that later phase arrives, so this choice does not block it. |
| database | PostgreSQL | Every flag must trace to a source record and every timeline item carries a provenance tag (Record / Insurance claim / You told us). PostgreSQL stores the structured, related data this needs — patients, encounters, claims, lab results, intake answers, evidence links, clinician decisions — with real foreign keys so a case summary can always point back to the exact record behind each flag. Its JSON support also lets you keep the raw FHIR bundles alongside the normalized fields you score on. |
| frontend | React | This product is three different web surfaces at once: a one-question-per-screen mobile symptom intake for patients, a risk-sorted clinician worklist with a drill-into-the-timeline case summary, and an animated side-by-side 'odyssey replay' for the demo viewer. React handles all three in one codebase, shares the timeline and evidence components between the patient and clinician views, and makes the interactive replay (collapsing a 6-year journey, showing lead-time) practical to build. |
<!-- sdlc:auto:end summary -->

<!-- sdlc:auto:start epics -->
## EPIC-001: Synthetic Data Ingestion and Unified Provenance-Tagged Timeline

Ingest the supplied synthetic FHIR R4 bundles and synthetic claims for each cohort persona and merge them into one unified patient timeline, where every entry is tagged with its provenance (Record / Insurance claim / You told us). This is the data foundation the engine scores and both the patient and clinician views read from. No synthetic-data generator is built: the PoC ingests and scores the supplied dataset v0.1 (personas synth-hero-01..06).

### US-001: Ingest synthetic FHIR R4 bundles

**Priority:** critical

> As a system operator setting up a demo, I want the supplied synthetic patient's FHIR R4 bundle loaded into the application, so that the patient's records, labs, imaging reports and notes are available to build the timeline and score risk.

| ID | Given | When | Then |
|---|---|---|---|
| AC-001 | a supplied dataset v0.1 FHIR R4 bundle for a cohort persona containing Patient, Encounter, Condition, Observation, MedicationRequest, Procedure, DiagnosticReport and clinical note resources | the operator loads the persona into the application | each supported resource is parsed and stored, and the operator sees a confirmation of how many entries were loaded by resource type |
| AC-002 | a FHIR bundle that contains a resource type the ingestion does not support | the operator loads the persona | the supported resources are still ingested and the unsupported entries are reported as skipped without aborting the load |
| AC-003 | an ingested persona | the operator views its record detail | no real patient identifiers are present and the data is marked as synthetic |

### US-002: Ingest synthetic insurance claims

**Priority:** critical

> As a system operator setting up a demo, I want the supplied synthetic claims for a persona loaded alongside their FHIR records, so that care-seeking patterns and codes that only appear in claims (for example repeat back-pain visits and NSAID fills) are available to the engine.

| ID | Given | When | Then |
|---|---|---|---|
| AC-004 | a supplied synthetic claims file for a persona using US ICD-10 diagnosis codes and claim dates | the operator loads the persona | each claim line is stored with its date, code and coded description, and the count of loaded claims is confirmed |
| AC-005 | a loaded persona with both FHIR records and claims | the operator views the ingestion summary | the record-sourced entries and the claim-sourced entries are each counted separately |

### US-003: Merge records and claims into one unified timeline with provenance tags

**Priority:** critical

> As a patient or clinician viewing a case, I want all records, claims and my intake answers merged into a single date-ordered timeline, each item tagged by where it came from, so that I can see the whole story in one place and spot where the gaps are.

| ID | Given | When | Then |
|---|---|---|---|
| AC-006 | a persona with ingested FHIR records, ingested claims and completed intake answers | the timeline is displayed | every entry appears in date order and carries exactly one provenance tag of Record, Insurance claim, or You told us |
| AC-007 | a timeline entry | I inspect it | it shows its date, a plain description, and its provenance tag |
| AC-008 | a persona whose reachable records begin only part way through their history | the timeline is displayed | the point before which no records are reachable is shown as a visible gap rather than left blank |

### US-004: Patient view of their own merged health story

**Priority:** high

> As a patient (on mobile web), I want to see my records and claims merged into one plain-language timeline with source tags, so that I understand my own history and can see what is connected and what is missing.

| ID | Given | When | Then |
|---|---|---|---|
| AC-009 | a patient who has opened their case on a mobile-sized screen | they open the Your health story view | the merged timeline is readable on the mobile layout and each item shows its date, plain-language description and provenance tag (Record / Insurance claim / You told us) |
| AC-010 | a patient viewing their health story | a period of their history has no reachable records | the gap is shown with plain-language text explaining that records for that period are not available, and no risk score or disease name appears anywhere on the view |

## EPIC-002: Patient Symptom Intake

A guided, roughly ten-minute patient symptom intake presented one question per screen, capturing the inflammatory-back-pain pattern items, NSAID response, family history and body-map details that mostly live only in the patient's own account. Intake answers feed the timeline (tagged You told us) and the risk engine. Load testing is out of scope; the ten-minute target is a design intent, not a load criterion.

### US-005: Complete a symptom intake one question per screen

**Priority:** high

> As a patient (on mobile web), I want to answer the symptom questions one at a time, each with a short explanation of why it is asked, so that I can give the details that are not in my records without being overwhelmed.

| ID | Given | When | Then |
|---|---|---|---|
| AC-011 | a patient starting the symptom intake on a mobile-sized screen | the intake opens | exactly one question is shown at a time with its answer options and a short 'why we ask' explanation, plus controls to go to the next and previous question |
| AC-012 | a patient part way through the intake | they answer a question and move forward | their answer is saved and the next unanswered question is shown |
| AC-013 | a patient who left the intake part way through | they return to the intake | their previously saved answers are retained and they resume at the first unanswered question |

### US-006: Capture inflammatory-back-pain pattern, NSAID response, family history and body map

**Priority:** high

> As a patient (on mobile web), I want the intake to ask about morning stiffness, night pain, exercise response, NSAID response, alternating buttock pain, family history and where my pain is, so that the signals that only I know are captured for the engine and my clinician.

| ID | Given | When | Then |
|---|---|---|---|
| AC-014 | a patient completing the intake | they reach the symptom-pattern questions | the intake includes items for morning stiffness duration, night pain, improvement with exercise, NSAID response, alternating buttock pain, family history (axSpA, uveitis, psoriasis, IBD) and a body map for pain location |
| AC-015 | a patient who has answered every intake question | they submit the intake | a completion confirmation is shown and each answer is added to the timeline tagged You told us |

## EPIC-003: Combined axSpA Risk Engine with Source-Linked Evidence

Score each patient for axSpA risk by combining a transparent ASAS/SPARTAN rules engine with a boosted-tree ML model trained server-side on the supplied synthetic cohort, producing a single risk tier (High / Moderate / Low / Insufficient history). Every flag is traceable to its source record, with evidence listed for and against. Condition logic and configuration are kept cleanly separated so a future condition pack is a configuration job; only axSpA is implemented now. Imaging-report detail is read by a hosted LLM over the synthetic report text. Model accuracy targets and load testing are out of scope for this PoC.

### US-007: Apply the ASAS/SPARTAN rules engine

**Priority:** critical

> As a clinician, I want the transparent ASAS/SPARTAN referral rules evaluated against the patient's data, so that I can see which recognised criteria are met or missing on a clinician-trusted baseline.

| ID | Given | When | Then |
|---|---|---|---|
| AC-016 | a patient with chronic back pain starting before age 45 and at least one ASAS flag in their data | the rules engine runs | the met ASAS/SPARTAN criteria are recorded, each linked to the timeline entries that satisfied it |
| AC-017 | a patient evaluated by the rules engine | the result is produced | both the criteria that are met and the criteria that are missing are listed, so no criterion is silently omitted |

### US-008: Train and apply the boosted-tree model server-side

**Priority:** high

> As a system operator, I want a boosted-tree model trained server-side on the supplied labeled synthetic cohort and applied to each patient, so that the model contributes a data-driven signal alongside the rules.

| ID | Given | When | Then |
|---|---|---|---|
| AC-018 | the supplied labeled synthetic cohort (dataset v0.1) | the operator runs model training | a boosted-tree model is trained server-side using tabular features only (no GPU or deep-learning step) and a trained model artifact is produced |
| AC-019 | a trained model and an ingested patient | scoring runs | the model produces a score for that patient that feeds into the combined risk tier |

### US-009: Combine rules and model into a single risk tier

**Priority:** critical

> As a clinician, I want the rules result and the model score combined into one risk tier for the patient, so that I get a single clear status rather than two conflicting numbers.

| ID | Given | When | Then |
|---|---|---|---|
| AC-020 | a patient with both a rules result and a model score | the engine produces the risk tier | a single tier of High, Moderate, Low or Insufficient history is shown |
| AC-021 | a look-alike patient (for example osteitis condensans ilii or fibromyalgia) whose rules fire positive but whose counter-evidence weighs against axSpA | the combined tier is produced | the tier is not High and the counter-evidence is listed |

### US-010: List source-linked evidence for and against each flag

**Priority:** critical

> As a clinician, I want every flag shown with the evidence for and against it, each item linked to its source timeline entry, so that I can trust the status and verify it myself.

| ID | Given | When | Then |
|---|---|---|---|
| AC-022 | a scored patient | the clinician views the evidence | the top evidence items for axSpA and the evidence against axSpA are each listed, and every item names its source timeline entry with a date |
| AC-023 | any flag contributing to the tier | the clinician inspects it | it is traceable to at least one source record, claim or intake answer and no flag appears without a source |

### US-011: Show an Insufficient history state that is never shown as Low

**Priority:** critical

> As a clinician, I want patients with too little reachable data marked Insufficient history, with a clear list of what is needed, so that no patient is given false reassurance from a Low tier.

| ID | Given | When | Then |
|---|---|---|---|
| AC-024 | a patient whose reachable history is too short or sparse to score confidently (for example only 10 months of reachable records) | the engine produces the tier | the tier is Insufficient history and is never shown as Low |
| AC-025 | a patient in the Insufficient history state | the clinician or patient views the case | a clear 'what we need' list is shown (for example completing the intake and supplying older records) |

### US-012: Read sacroiliitis and erosion detail from radiology report text via a hosted LLM

**Priority:** high

> As a system operator, I want the synthetic radiology report text interpreted by a hosted language model for sacroiliitis and erosion detail, so that the deciding imaging detail in look-alike cases is captured as evidence.

| ID | Given | When | Then |
|---|---|---|---|
| AC-026 | a configured hosted LLM API key of the form <your-llm-api-key> and a persona with a synthetic radiology report | the engine processes the report text | the extracted imaging findings (for example iliac-side-only sclerosis, presence or absence of erosions, bone marrow edema) are stored as evidence linked to that report entry |
| AC-027 | no LLM API key is configured | the engine runs | scoring still completes using the remaining signals and the missing imaging interpretation is reported rather than silently treated as negative |
| AC-028 | an interpreted radiology report that shows findings weighing against axSpA (for example iliac-side-only sclerosis with no erosions) | the evidence is assembled | those findings appear in the evidence-against list for that patient |

### US-013: Keep axSpA condition logic separated as configuration

**Priority:** medium

> As a future maintainer, I want the axSpA rules, codes and thresholds kept in a cleanly separated condition configuration rather than hard-wired across the app, so that a future condition pack is a configuration job and not a rebuild.

| ID | Given | When | Then |
|---|---|---|---|
| AC-029 | the delivered PoC | a maintainer inspects where the axSpA criteria, signal codes and tier thresholds live | they are held in a separated condition configuration for axSpA, distinct from the generic ingestion, timeline and UI code |
| AC-030 | the PoC implements only axSpA | the condition configuration is reviewed | no generic multi-condition framework is required to be present, consistent with the decision to build only axSpA now |

## EPIC-004: Patient Visit-Prep Summary and Case Sharing

From the same scored data, produce a patient-facing visit-prep summary in plain language: the timeline story, the patterns worth raising, and questions to ask. To stay within the FDA clinician-facing CDS exemption, the patient side never shows a risk score or names a likely disease. The patient can share the case with a clinician via a shareable link or QR code (no real EHR inbox integration), and after a workup the patient sees a plain, non-alarming update.

### US-014: Produce a patient visit-prep summary with patterns and questions, no risk score

**Priority:** high

> As a patient (on mobile web), I want a plain-language summary of my history with the patterns worth raising and questions to ask my clinician, so that I can have a more productive visit without re-telling my whole history.

| ID | Given | When | Then |
|---|---|---|---|
| AC-031 | a patient who has records loaded and intake completed | they open their visit-prep summary | it shows a plain-language account of their timeline, the patterns worth raising, and suggested questions to ask |
| AC-032 | a patient viewing any part of their visit-prep summary | the content is displayed | no risk tier, risk score or named likely disease appears anywhere on the patient side |

### US-015: Share the case with a clinician by link or QR code

**Priority:** high

> As a patient (on mobile web), I want to share my prepared case with a clinician via a shareable link or QR code, so that my clinician starts from my evidence instead of from zero.

| ID | Given | When | Then |
|---|---|---|---|
| AC-033 | a patient with a completed visit-prep summary | they choose to share their case | a shareable link and a QR code for the case are generated |
| AC-034 | a clinician who opens a shared case link or scans the QR code | the link is valid | the clinician case view for that patient opens; no real EHR inbox or referral-network integration is involved |

### US-016: Show the patient a plain, non-alarming post-workup update

**Priority:** medium

> As a patient (on mobile web), I want a clear, calm update after my workup is recorded telling me what was looked at and what was ruled out, so that I understand the outcome without alarm or a diagnosis being stated to me.

| ID | Given | When | Then |
|---|---|---|---|
| AC-035 | a clinician has recorded a post-workup outcome for a patient (for example axSpA ruled out) | the patient views their case | they see a plain-language, non-alarming update describing what was checked and what was ruled out, with no risk score shown |

## EPIC-005: Clinician Worklist, Case Summary and Decision Capture

Give clinicians (PCP and rheumatologist) a risk-sorted worklist and a one-page case summary built for a short visit: risk tier, top source-linked evidence for and against, ASAS/SPARTAN criteria met/missing, conflicting record labels, and a suggested workup with reasoning. Clinicians verify any item in one click, record a decision with a reason, and later capture the post-workup outcome which adjusts the tier. The suggested workup never orders, schedules or bills; it is advisory only.

### US-017: See a risk-sorted clinician worklist

**Priority:** high

> As a clinician, I want my patients listed and sorted by risk status with a one-line reason and how much history is reachable, so that I can see who most needs attention first.

| ID | Given | When | Then |
|---|---|---|---|
| AC-036 | several scored patients | the clinician opens the worklist | patients are listed sorted by risk status with each row showing the tier, a one-line reason, and an indication of how much history is reachable |
| AC-037 | a patient in the Insufficient history state | they appear in the worklist | they are shown as Insufficient history and never as Low |

### US-018: Read a one-page case summary with evidence for and against and criteria met/missing

**Priority:** critical

> As a clinician, I want a single-page case summary with the risk tier, top evidence for and against, and ASAS/SPARTAN criteria met or missing, so that I can decide whether to refer or test within a short visit.

| ID | Given | When | Then |
|---|---|---|---|
| AC-038 | a scored patient | the clinician opens the case summary | the top card shows the risk tier, and the page lists the top evidence for axSpA, the evidence against, and which ASAS/SPARTAN criteria are met and missing |
| AC-039 | a case summary | the clinician reads it | every evidence item shows its date and source, consistent with evidence-first presentation |

### US-019: Drill down from any evidence item to its source timeline entry in one click

**Priority:** high

> As a clinician, I want to open the source timeline entry behind any evidence item in one click, so that I can verify a flag myself before acting on it.

| ID | Given | When | Then |
|---|---|---|---|
| AC-040 | a case summary with evidence items | the clinician selects an evidence item | the corresponding source timeline entry opens, showing its date, description and provenance tag |

### US-020: Surface conflicting record labels on the case summary

**Priority:** high

> As a clinician, I want labels already in the record that may not fit (for example fibromyalgia or anxiety) called out on the summary, so that I am not misled by a prior informal label.

| ID | Given | When | Then |
|---|---|---|---|
| AC-041 | a patient whose record carries a label that conflicts with the axSpA signal (for example a fibromyalgia label alongside enthesitis and NSAID response) | the clinician views the case summary | the conflicting label is surfaced with a plain note on why it may not fully explain the findings |

### US-021: Show a suggested workup with reasoning

**Priority:** high

> As a clinician, I want a suggested workup (for example CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral) with the reasoning for each, so that I know what would confirm or rule out axSpA.

| ID | Given | When | Then |
|---|---|---|---|
| AC-042 | a scored patient who is not in the Insufficient history state | the clinician views the case summary | a suggested workup is shown with the reasoning behind each item |
| AC-043 | a suggested workup is displayed | the clinician reads it | it is advisory only and performs no ordering, scheduling or billing action |

### US-022: Capture a clinician decision with a reason

**Priority:** high

> As a clinician, I want to record my decision (agree, disagree, or need more info) with a reason, so that my feedback is stored to tune the engine later.

| ID | Given | When | Then |
|---|---|---|---|
| AC-044 | a clinician viewing a case summary | they record a decision of agree, disagree or need more info with a reason | the decision and reason are saved against that patient and remain visible on the case |
| AC-045 | stored clinician decisions | the system is reviewed | the feedback is retained for later engine tuning and no automated retraining pipeline runs in the PoC |

### US-023: Capture a post-workup outcome and adjust the tier

**Priority:** medium

> As a clinician, I want to record the post-workup outcome for a flagged patient and have the tier updated, so that a flag that proved negative is corrected and the record reflects reality.

| ID | Given | When | Then |
|---|---|---|---|
| AC-046 | a patient who was flagged and has had a workup (HLA-B27, CRP, MRI) returning negative | the clinician records the negative outcome | the outcome is saved and the risk tier is lowered to reflect it |
| AC-047 | a recorded post-workup outcome | the patient later views their case | a plain, non-alarming update reflecting that outcome is available on the patient side |

## EPIC-006: Demo Odyssey Replay and Scripted Journeys

A demo viewer watches a side-by-side 'what happened vs. with the copilot' odyssey replay for a persona, showing the facts nobody connected and the lead time the copilot would have provided versus the simulated diagnosis date. The build must correctly handle all seven scripted journeys in the supplied cohort, including the edge states (Insufficient history and post-workup-negative).

### US-024: Watch a side-by-side odyssey replay with lead time

**Priority:** high

> As a demo viewer, I want a side-by-side replay of what actually happened versus what would have happened with the copilot, including the lead time, so that I can see the diagnostic odyssey visibly shortened.

| ID | Given | When | Then |
|---|---|---|---|
| AC-048 | a persona with a simulated diagnosis date | the demo viewer runs the odyssey replay | a side-by-side view shows the real journey and the copilot journey, highlighting the facts that were never connected |
| AC-049 | a persona flagged earlier than their simulated diagnosis date | the replay runs | the lead time (how much earlier the copilot would have flagged the patient than the simulated diagnosis date) is displayed |

### US-025: Handle all seven scripted journeys correctly

**Priority:** critical

> As a demo viewer, I want each of the seven scripted journeys to behave as specified, so that the demo is credible on the hard cases, not just the textbook one.

| ID | Given | When | Then |
|---|---|---|---|
| AC-050 | the strong-signal persona (synth-hero-01) | scored | the patient is flagged High at least two years before the simulated diagnosis date with a full suggested workup |
| AC-051 | the weak/atypical persona (synth-hero-02) carrying fibromyalgia and anxiety labels | scored | the tier is Moderate or High, the conflicting labels are named, and the summary shows why fibromyalgia may not explain the findings |
| AC-052 | the osteitis-condensans-ilii look-alike persona (synth-hero-03) | scored | the tier is not High, evidence for and against is shown, and the alternative (osteitis condensans ilii) is named |
| AC-053 | the side-door persona (synth-hero-04) whose back care is invisible in claims | the intake is completed and scoring runs | the patient is flagged with uveitis cited as top evidence joined to the intake answers |
| AC-054 | the insufficient-data persona (synth-hero-05) with only about ten months of reachable records | scored | the tier is Insufficient history, never Low, with a clear 'what we need' list |
| AC-055 | the fibromyalgia look-alike persona (synth-hero-06) | scored | the tier is at most Moderate with the counter-evidence from labs and NSAID response listed |
| AC-056 | any flagged look-alike whose workup returns negative | the clinician records the outcome | the outcome is captured, the tier is lowered, and the patient sees a clear non-alarming update |

## EPIC-007: Access by Invite Link or Demo Persona Pick

Access to a patient or clinician view is by clinician-issued invite link or by picking a demo persona, rather than full production identity management. There are no payments, billing or subscriptions. Authentication is lightweight for the demo, but sign-in and session security are still stated as checkable outcomes. The product is an internal/demo PoC on synthetic data with no HIPAA/PHI obligations.

### US-026: Enter a patient or clinician view via invite link or persona pick

**Priority:** high

> As a demo participant or invited user, I want to open a patient or clinician view from an invite link or by picking a demo persona, so that I can use the PoC without full production identity management.

| ID | Given | When | Then |
|---|---|---|---|
| AC-057 | a valid clinician-issued invite link | the recipient opens it | they enter the intended patient or clinician view for the associated persona |
| AC-058 | a demo viewer on the persona-pick screen | they pick one of the synthetic personas (synth-hero-01..06) | the corresponding patient or clinician view opens for that persona |
| AC-059 | any screen in the PoC | a user looks for payment, billing or subscription features | none are present |

### US-027: Enforce checkable sign-in and session security outcomes

**Priority:** medium

> As a security reviewer, I want sessions to expire, signing out to end the session, and any stored credential to be hashed, so that the lightweight access still behaves safely and can be verified.

| ID | Given | When | Then |
|---|---|---|---|
| AC-060 | a signed-in session | the session's validity period elapses | the session expires and the user must re-enter through their invite link or persona pick to continue |
| AC-061 | a signed-in user | they sign out | their session is ended and the protected views are no longer accessible without re-entering |
| AC-062 | any account password stored by the PoC | its stored form is inspected | it is stored only as a hash and never in readable form, and any placeholder credential is shown as <set-at-first-login> |
<!-- sdlc:auto:end epics -->
