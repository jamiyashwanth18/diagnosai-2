# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Ingest supplied synthetic FHIR R4 bundles and claims for each cohort persona and merge them into one unified, provenance-tagged timeline -- the data foundation for scoring and both patient and clinician views.

No synthetic-data generator is built: the PoC ingests and scores the supplied dataset v0.1 (personas synth-hero-01..06).

**Related:** US-001, US-002, US-003, US-004, REQ-FEAT-INGESTION, REQ-FEAT-TIMELINE, NFR-008

### EPIC-002 · approved · source: planning:EPIC-002

Deliver a guided, roughly ten-minute patient symptom intake presented one question per screen, capturing inflammatory-back-pain pattern, NSAID response, family history and body-map details.

Intake answers feed the timeline (tagged You told us) and the risk engine. Load testing is out of scope; the ten-minute target is a design intent, not a load criterion.

**Related:** US-005, US-006, REQ-FEAT-INTAKE, NFR-002, NFR-007

### EPIC-003 · approved · source: planning:EPIC-003

Score each patient for axSpA risk by combining a transparent ASAS/SPARTAN rules engine with a boosted-tree ML model trained server-side on the supplied synthetic cohort, producing a single, fully traceable risk tier.

Condition logic and configuration are kept cleanly separated so a future condition pack is a configuration job; only axSpA is implemented now. Imaging-report detail is read by a hosted LLM over synthetic report text. Model accuracy targets and load testing are out of scope for this PoC.

**Related:** US-007, US-008, US-009, US-010, US-011, US-012, US-013, REQ-FEAT-RISKENGINE, NFR-009, NFR-010, NFR-013, NFR-015

### EPIC-004 · approved · source: planning:EPIC-004

From the same scored data, produce a patient-facing visit-prep summary in plain language -- timeline story, patterns worth raising, questions to ask -- with case sharing by link or QR code and a calm post-workup update.

To stay within the FDA clinician-facing CDS exemption, the patient side never shows a risk score or names a likely disease. No real EHR inbox integration is involved in sharing.

**Related:** US-014, US-015, US-016, REQ-FEAT-SUMMARY, NFR-006

### EPIC-005 · approved · source: planning:EPIC-005

Give clinicians a risk-sorted worklist and a one-page case summary built for a short visit: risk tier, source-linked evidence, ASAS/SPARTAN criteria, conflicting labels, and an advisory suggested workup.

Clinicians verify any item in one click, record a decision with a reason, and later capture the post-workup outcome which adjusts the tier. The suggested workup never orders, schedules or bills; it is advisory only.

**Related:** US-017, US-018, US-019, US-020, US-021, US-022, US-023, REQ-FEAT-WORKLIST, NFR-003

### EPIC-006 · approved · source: planning:EPIC-006

A demo viewer watches a side-by-side 'what happened vs. with the copilot' odyssey replay for a persona, showing facts nobody connected and the lead time the copilot would have provided.

The build must correctly handle all seven scripted journeys in the supplied cohort, including the edge states (Insufficient history and post-workup-negative).

**Related:** US-024, US-025, REQ-FEAT-REPLAY

### EPIC-007 · approved · source: planning:EPIC-007

Access to a patient or clinician view is by clinician-issued invite link or demo persona pick, rather than full production identity management; no payments, billing or subscriptions exist.

Authentication is lightweight for the demo, but sign-in and session security are still stated as checkable outcomes. The product is an internal/demo PoC on synthetic data with no HIPAA/PHI obligations.

**Related:** US-026, US-027, REQ-FEAT-ACCESS, NFR-004, NFR-005
<!-- sdlc:auto:end narrative -->
