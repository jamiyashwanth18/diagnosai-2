# Sprint Plan

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start sprints -->
## Sprint 1: Sprint 1

Ingest synthetic FHIR bundles and claims; stand up invite-link/persona-pick access

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-001 | Story | Ingest synthetic FHIR R4 bundles | 8 | backend-agent | — |
| ↳ US-001-T1 | Task | Parse and store FHIR resources by type | — | backend-agent | — |
| ↳ US-001-T2 | Task | Store raw FHIR bundle in S3 | — | backend-agent | — |
| ↳ US-001-T3 | Task | Implement ingest-summary endpoint | — | backend-agent | — |
| US-002 | Story | Ingest synthetic insurance claims | 5 | backend-agent | US-001 |
| US-026 | Story | Enter a patient or clinician view via invite link or persona pick | 5 | backend-agent | — |

## Sprint 2: Sprint 2

Merge records/claims into the unified provenance timeline; train the boosted-tree model; enforce session security

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-003 | Story | Merge records and claims into one unified timeline with provenance tags | 8 | backend-agent | US-001, US-002 |
| ↳ US-003-T1 | Task | Implement timeline merge logic | — | backend-agent | — |
| ↳ US-003-T2 | Task | Implement history-gap detection | — | backend-agent | — |
| ↳ US-003-T3 | Task | Build timeline endpoint | — | backend-agent | — |
| US-008 | Story | Train and apply the boosted-tree model server-side | 8 | backend-agent | US-001 |
| ↳ US-008-T1 | Task | Build tabular feature extraction | — | backend-agent | — |
| ↳ US-008-T2 | Task | Train and persist boosted-tree model | — | backend-agent | — |
| ↳ US-008-T3 | Task | Implement per-patient scoring | — | backend-agent | — |
| US-027 | Story | Enforce checkable sign-in and session security outcomes | 3 | security-agent | US-026 |

## Sprint 3: Sprint 3

Ship the one-question-per-screen patient intake and the patient health-story timeline view

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-004 | Story | Patient view of their own merged health story | 5 | frontend-agent | US-003 |
| US-005 | Story | Complete a symptom intake one question per screen | 8 | frontend-agent | — |
| ↳ US-005-T1 | Task | Build intake save/resume endpoints | — | backend-agent | — |
| ↳ US-005-T2 | Task | Build one-question-per-screen flow | — | frontend-agent | — |
| ↳ US-005-T3 | Task | Implement resume-at-first-unanswered logic | — | frontend-agent | — |
| US-006 | Story | Capture inflammatory-back-pain pattern, NSAID response, family history and body map | 5 | frontend-agent | US-005 |

## Sprint 4: Sprint 4

Apply ASAS/SPARTAN rules, interpret radiology text via Claude, separate axSpA config

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-007 | Story | Apply the ASAS/SPARTAN rules engine | 8 | backend-agent | US-003, US-006 |
| ↳ US-007-T1 | Task | Implement ASAS/SPARTAN rule evaluation | — | backend-agent | — |
| ↳ US-007-T2 | Task | Link met criteria to source entries | — | backend-agent | — |
| ↳ US-007-T3 | Task | Produce missing-criteria list | — | backend-agent | — |
| US-012 | Story | Read sacroiliitis and erosion detail from radiology report text via a hosted LLM | 8 | integration-agent | US-001 |
| ↳ US-012-T1 | Task | Integrate Claude for radiology extraction | — | integration-agent | — |
| ↳ US-012-T2 | Task | Store structured imaging findings | — | backend-agent | — |
| ↳ US-012-T3 | Task | Implement missing-key fallback | — | backend-agent | — |
| US-013 | Story | Keep axSpA condition logic separated as configuration | 2 | backend-agent | US-007 |

## Sprint 5: Sprint 5

Combine rules and model into one risk tier with evidence and insufficient-history handling; ship the patient visit-prep summary

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-009 | Story | Combine rules and model into a single risk tier | 5 | backend-agent | US-007, US-008 |
| US-010 | Story | List source-linked evidence for and against each flag | 5 | backend-agent | US-009 |
| US-011 | Story | Show an Insufficient history state that is never shown as Low | 3 | backend-agent | US-009 |
| US-014 | Story | Produce a patient visit-prep summary with patterns and questions, no risk score | 5 | frontend-agent | US-003, US-006 |

## Sprint 6: Sprint 6

Deliver the clinician case summary, risk-sorted worklist and case sharing

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-015 | Story | Share the case with a clinician by link or QR code | 5 | backend-agent | US-014 |
| US-017 | Story | See a risk-sorted clinician worklist | 5 | frontend-agent | US-009, US-011 |
| US-018 | Story | Read a one-page case summary with evidence for and against and criteria met/missing | 8 | frontend-agent | US-009, US-010, US-007 |
| ↳ US-018-T1 | Task | Build case-summary aggregation endpoint | — | backend-agent | — |
| ↳ US-018-T2 | Task | Build one-page case summary view | — | frontend-agent | — |
| ↳ US-018-T3 | Task | Display criteria met/missing section | — | frontend-agent | — |

## Sprint 7: Sprint 7

Add evidence drill-down, conflicting-label surfacing, suggested workup, clinician decisions and post-workup outcome capture

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-019 | Story | Drill down from any evidence item to its source timeline entry in one click | 3 | frontend-agent | US-010, US-018 |
| US-020 | Story | Surface conflicting record labels on the case summary | 3 | backend-agent | US-018 |
| US-021 | Story | Show a suggested workup with reasoning | 5 | backend-agent | US-009, US-018 |
| US-022 | Story | Capture a clinician decision with a reason | 3 | backend-agent | US-018 |
| US-023 | Story | Capture a post-workup outcome and adjust the tier | 5 | backend-agent | US-022 |

## Sprint 8: Sprint 8

Deliver the patient post-workup update and odyssey replay, and validate all seven scripted cohort journeys

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-016 | Story | Show the patient a plain, non-alarming post-workup update | 3 | frontend-agent | US-023 |
| US-024 | Story | Watch a side-by-side odyssey replay with lead time | 8 | frontend-agent | US-003, US-009 |
| ↳ US-024-T1 | Task | Build replay/lead-time endpoint | — | backend-agent | — |
| ↳ US-024-T2 | Task | Build side-by-side replay view | — | frontend-agent | — |
| ↳ US-024-T3 | Task | Highlight disconnected facts | — | frontend-agent | — |
| US-025 | Story | Handle all seven scripted journeys correctly | 8 | qa-agent | US-007, US-008, US-009, US-010, US-011, US-012, US-020, US-023 |
| ↳ US-025-T1 | Task | Write scripted-journey validation suite | — | qa-agent | — |
| ↳ US-025-T2 | Task | Tune look-alike and insufficient-history thresholds | — | backend-agent | — |
| ↳ US-025-T3 | Task | Verify post-workup-negative flow end to end | — | qa-agent | — |

## Unscheduled

_Nothing unscheduled._
<!-- sdlc:auto:end sprints -->
