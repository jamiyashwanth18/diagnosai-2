# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Ingest supplied synthetic FHIR R4 bundles and claims per persona and merge them into one unified, provenance-tagged timeline. This is the data foundation the risk engine and both patient/clinician views read from.

Goal: ingest the supplied synthetic FHIR R4 bundles and synthetic claims for each cohort persona and merge them into one unified patient timeline, with every entry tagged by provenance (Record / Insurance claim / You told us). No synthetic-data generator is built in this PoC -- it ingests and scores the supplied dataset v0.1 (personas synth-hero-01..06). Stories: US-001 (ingest FHIR bundles), US-002 (ingest claims), US-003 (merge into unified provenance timeline), US-004 (patient view of merged health story).

**Related:** US-001, US-002, US-003, US-004

### EPIC-002 · approved · source: planning:EPIC-002

A guided, roughly ten-minute, one-question-per-screen patient symptom intake capturing signals that mostly live only in the patient's own account. Answers feed the timeline (tagged You told us) and the risk engine.

Goal: capture the inflammatory-back-pain pattern items, NSAID response, family history and body-map details via a one-question-per-screen intake. Load testing is out of scope; the ten-minute target is a design intent, not a load criterion. Stories: US-005 (one question per screen, save/resume), US-006 (capture symptom-pattern, NSAID response, family history, body map).

**Related:** US-005, US-006

### EPIC-003 · approved · source: planning:EPIC-003

Score each patient for axSpA risk by combining a transparent ASAS/SPARTAN rules engine with a boosted-tree ML model trained server-side on the supplied synthetic cohort, producing one risk tier with source-linked evidence.

Goal: produce a single risk tier (High / Moderate / Low / Insufficient history) from combined rules + ML signals, with every flag traceable to its source record and evidence listed for and against. Condition logic and configuration are kept cleanly separated so a future condition pack is a configuration job; only axSpA is implemented now. Imaging-report detail is read by a hosted LLM over synthetic report text. Model accuracy targets and load testing are out of scope for this PoC. Stories: US-007 (ASAS/SPARTAN rules), US-008 (train/apply boosted-tree model), US-009 (combine into single tier), US-010 (source-linked evidence for/against), US-011 (Insufficient history state, never shown as Low), US-012 (LLM-read radiology detail), US-013 (axSpA config kept separated).

**Related:** US-007, US-008, US-009, US-010, US-011, US-012, US-013

### EPIC-004 · approved · source: planning:EPIC-004

Produce a patient-facing visit-prep summary (timeline story, patterns, questions) with no risk score or disease name shown, to stay within the FDA clinician-facing CDS exemption; patient can share the case and sees a non-alarming post-workup update.

Goal: from the same scored data, produce a plain-language patient visit-prep summary; the patient side never shows a risk score or names a likely disease. The patient can share the case with a clinician via a shareable link or QR code (no real EHR inbox integration), and after a workup sees a plain, non-alarming update. Stories: US-014 (visit-prep summary, no risk score), US-015 (share via link/QR code), US-016 (plain post-workup update).

**Related:** US-014, US-015, US-016

### EPIC-005 · approved · source: planning:EPIC-005

Give clinicians a risk-sorted worklist and a one-page case summary built for a short visit, with one-click evidence drill-down, conflicting-label surfacing, advisory suggested workup, decision capture, and post-workup outcome capture that adjusts the tier.

Goal: deliver risk tier, top source-linked evidence for and against, ASAS/SPARTAN criteria met/missing, conflicting record labels, and a suggested workup with reasoning on a one-page case summary. Clinicians verify any item in one click, record a decision with a reason, and later capture the post-workup outcome which adjusts the tier. The suggested workup never orders, schedules or bills; it is advisory only. Stories: US-017 (risk-sorted worklist), US-018 (one-page case summary), US-019 (evidence drill-down), US-020 (conflicting-label surfacing), US-021 (suggested workup with reasoning), US-022 (decision capture with reason), US-023 (post-workup outcome adjusts tier).

**Related:** US-017, US-018, US-019, US-020, US-021, US-022, US-023

### EPIC-006 · approved · source: planning:EPIC-006

A demo viewer watches a side-by-side 'what happened vs. with the copilot' odyssey replay showing the lead time gained; the build must correctly handle all seven scripted cohort journeys, including edge states.

Goal: show facts nobody connected and the lead time the copilot would have provided versus the simulated diagnosis date, in a side-by-side replay for a persona. The build must correctly handle all seven scripted journeys in the supplied cohort, including the edge states (Insufficient history and post-workup-negative). Stories: US-024 (side-by-side replay with lead time), US-025 (handle all seven scripted journeys correctly).

**Related:** US-024, US-025

### EPIC-007 · approved · source: planning:EPIC-007

Access to patient/clinician views is via clinician-issued invite link or demo persona pick rather than full production identity management; no payments/billing exist, and lightweight auth still has checkable sign-in and session-security outcomes.

Goal: enable access by invite link or persona pick instead of full production identity management, with no payments, billing or subscriptions. Authentication is lightweight for the demo, but sign-in and session security are still stated as checkable outcomes. The product is an internal/demo PoC on synthetic data with no HIPAA/PHI obligations. Stories: US-026 (enter via invite link or persona pick), US-027 (checkable sign-in/session-security outcomes).

**Related:** US-026, US-027

### SPRINT-1 · approved · source: planning:Sprint 1

Sprint 1 of 8 (capacity 20): ingest synthetic FHIR bundles and claims, and stand up invite-link/persona-pick access.

Goal as stated in the approved Plan v1: "Ingest synthetic FHIR bundles and claims; stand up invite-link/persona-pick access." Capacity: 20. Mapped by goal text to US-001 (ingest FHIR bundles), US-002 (ingest claims), US-026 (invite-link/persona-pick access).

**Related:** US-001, US-002, US-026

### SPRINT-2 · approved · source: planning:Sprint 2

Sprint 2 of 8 (capacity 20): merge records/claims into the unified provenance timeline, train the boosted-tree model, and enforce session security.

Goal as stated in the approved Plan v1: "Merge records/claims into the unified provenance timeline; train the boosted-tree model; enforce session security." Capacity: 20. Mapped by goal text to US-003 (unified provenance timeline), US-008 (train boosted-tree model), US-027 (session security).

**Related:** US-003, US-008, US-027

### SPRINT-3 · approved · source: planning:Sprint 3

Sprint 3 of 8 (capacity 20): ship the one-question-per-screen patient intake and the patient health-story timeline view.

Goal as stated in the approved Plan v1: "Ship the one-question-per-screen patient intake and the patient health-story timeline view." Capacity: 20. Mapped by goal text to US-005 (one-question-per-screen intake), US-006 (symptom-pattern capture), US-004 (patient health-story view).

**Related:** US-005, US-006, US-004

### SPRINT-4 · approved · source: planning:Sprint 4

Sprint 4 of 8 (capacity 20): apply ASAS/SPARTAN rules, interpret radiology text via a hosted LLM, and separate axSpA configuration.

Goal as stated in the approved Plan v1: "Apply ASAS/SPARTAN rules, interpret radiology text via Claude, separate axSpA config." Capacity: 20. Mapped by goal text to US-007 (ASAS/SPARTAN rules engine), US-012 (radiology text via hosted LLM), US-013 (axSpA config separated).

**Related:** US-007, US-012, US-013

### SPRINT-5 · approved · source: planning:Sprint 5

Sprint 5 of 8 (capacity 20): combine rules and model into one risk tier with evidence and insufficient-history handling, and ship the patient visit-prep summary.

Goal as stated in the approved Plan v1: "Combine rules and model into one risk tier with evidence and insufficient-history handling; ship the patient visit-prep summary." Capacity: 20. Mapped by goal text to US-009 (combined tier), US-010 (source-linked evidence), US-011 (Insufficient history state), US-014 (patient visit-prep summary).

**Related:** US-009, US-010, US-011, US-014

### SPRINT-6 · approved · source: planning:Sprint 6

Sprint 6 of 8 (capacity 20): deliver the clinician case summary, risk-sorted worklist, and case sharing.

Goal as stated in the approved Plan v1: "Deliver the clinician case summary, risk-sorted worklist and case sharing." Capacity: 20. Mapped by goal text to US-018 (one-page case summary), US-017 (risk-sorted worklist), US-015 (case sharing via link/QR code).

**Related:** US-017, US-018, US-015

### SPRINT-7 · approved · source: planning:Sprint 7

Sprint 7 of 8 (capacity 20): add evidence drill-down, conflicting-label surfacing, suggested workup, clinician decision capture, and post-workup outcome capture.

Goal as stated in the approved Plan v1: "Add evidence drill-down, conflicting-label surfacing, suggested workup, clinician decisions and post-workup outcome capture." Capacity: 20. Mapped by goal text to US-019 (evidence drill-down), US-020 (conflicting-label surfacing), US-021 (suggested workup), US-022 (decision capture), US-023 (post-workup outcome capture).

**Related:** US-019, US-020, US-021, US-022, US-023

### SPRINT-8 · approved · source: planning:Sprint 8

Sprint 8 of 8 (capacity 20): deliver the patient post-workup update and odyssey replay, and validate all seven scripted cohort journeys.

Goal as stated in the approved Plan v1: "Deliver the patient post-workup update and odyssey replay, and validate all seven scripted cohort journeys." Capacity: 20. Mapped by goal text to US-016 (patient post-workup update), US-024 (odyssey replay with lead time), US-025 (validate seven scripted journeys).

**Related:** US-016, US-024, US-025
<!-- sdlc:auto:end narrative -->
