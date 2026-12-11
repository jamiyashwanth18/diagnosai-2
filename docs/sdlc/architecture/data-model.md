# Data Model

<!-- sdlc:auto:start entities -->
### personas

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| cohort_code | varchar | False | — | False |
| display_name | varchar | False | — | False |
| is_synthetic | boolean | False | — | False |
| simulated_diagnosis_date | date | False | — | True |
| ingest_status | varchar | False | — | False |
| created_at | timestamptz | False | — | False |

### fhir_resources

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| resource_type | varchar | False | — | False |
| resource_date | date | False | — | True |
| supported | boolean | False | — | False |
| raw_json | jsonb | False | — | False |
| s3_key | varchar | False | — | True |

### claims

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| claim_date | date | False | — | False |
| icd10_code | varchar | False | — | False |
| coded_description | varchar | False | — | False |

### intake_answers

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| question_key | varchar | False | — | False |
| answer_value | jsonb | False | — | False |
| answered_at | timestamptz | False | — | False |

### timeline_entries

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| entry_date | date | False | — | False |
| provenance | varchar | False | — | False |
| description | text | False | — | False |
| source_resource_id | uuid | False | fhir_resources.id | True |
| source_claim_id | uuid | False | claims.id | True |
| source_intake_id | uuid | False | intake_answers.id | True |

### imaging_findings

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| timeline_entry_id | uuid | False | timeline_entries.id | False |
| findings | jsonb | False | — | False |
| llm_available | boolean | False | — | False |
| cited_text | text | False | — | True |

### risk_results

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| tier | varchar | False | — | False |
| one_line_reason | text | False | — | False |
| model_score | numeric | False | — | True |
| reachable_history_months | integer | False | — | True |
| what_we_need | jsonb | False | — | True |
| scored_at | timestamptz | False | — | False |

### criteria_results

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| risk_result_id | uuid | False | risk_results.id | False |
| criterion_key | varchar | False | — | False |
| is_met | boolean | False | — | False |
| supporting_entry_ids | jsonb | False | — | True |

### evidence_items

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| risk_result_id | uuid | False | risk_results.id | False |
| direction | varchar | False | — | False |
| label | text | False | — | False |
| source_timeline_entry_id | uuid | False | timeline_entries.id | False |
| is_conflicting_label | boolean | False | — | False |

### suggested_workup_items

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| risk_result_id | uuid | False | risk_results.id | False |
| item_name | varchar | False | — | False |
| reasoning | text | False | — | False |

### clinician_decisions

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| decision | varchar | False | — | False |
| reason | text | False | — | False |
| session_id | uuid | False | sessions.id | True |
| created_at | timestamptz | False | — | False |

### workup_outcomes

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| outcome | varchar | False | — | False |
| details | text | False | — | True |
| patient_update_text | text | False | — | True |
| recorded_at | timestamptz | False | — | False |

### model_artifacts

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| version | varchar | False | — | False |
| s3_key | varchar | False | — | False |
| feature_list | jsonb | False | — | False |
| trained_at | timestamptz | False | — | False |

### invites

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| target_view | varchar | False | — | False |
| token_hash | varchar | False | — | False |
| is_share_link | boolean | False | — | False |
| expires_at | timestamptz | False | — | True |

### sessions

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | personas.id | False |
| role | varchar | False | — | False |
| token_hash | varchar | False | — | False |
| expires_at | timestamptz | False | — | False |
| revoked_at | timestamptz | False | — | True |
<!-- sdlc:auto:end entities -->

<!-- sdlc:auto:start relationships -->
| Source | Target | Type |
|---|---|---|
| personas | fhir_resources | one-to-many |
| personas | claims | one-to-many |
| personas | intake_answers | one-to-many |
| personas | timeline_entries | one-to-many |
| timeline_entries | imaging_findings | one-to-many |
| personas | risk_results | one-to-many |
| risk_results | criteria_results | one-to-many |
| risk_results | evidence_items | one-to-many |
| risk_results | suggested_workup_items | one-to-many |
| timeline_entries | evidence_items | one-to-many |
| personas | clinician_decisions | one-to-many |
| personas | workup_outcomes | one-to-many |
| personas | invites | one-to-many |
| personas | sessions | one-to-many |
<!-- sdlc:auto:end relationships -->

<!-- sdlc:auto:start er-diagram -->
```mermaid
erDiagram
  personas {
    uuid id PK
    varchar cohort_code
    varchar display_name
    boolean is_synthetic
    date simulated_diagnosis_date
    varchar ingest_status
    timestamptz created_at
  }
  fhir_resources {
    uuid id PK
    uuid persona_id FK
    varchar resource_type
    date resource_date
    boolean supported
    jsonb raw_json
    varchar s3_key
  }
  claims {
    uuid id PK
    uuid persona_id FK
    date claim_date
    varchar icd10_code
    varchar coded_description
  }
  intake_answers {
    uuid id PK
    uuid persona_id FK
    varchar question_key
    jsonb answer_value
    timestamptz answered_at
  }
  timeline_entries {
    uuid id PK
    uuid persona_id FK
    date entry_date
    varchar provenance
    text description
    uuid source_resource_id FK
    uuid source_claim_id FK
    uuid source_intake_id FK
  }
  imaging_findings {
    uuid id PK
    uuid persona_id FK
    uuid timeline_entry_id FK
    jsonb findings
    boolean llm_available
    text cited_text
  }
  risk_results {
    uuid id PK
    uuid persona_id FK
    varchar tier
    text one_line_reason
    numeric model_score
    integer reachable_history_months
    jsonb what_we_need
    timestamptz scored_at
  }
  criteria_results {
    uuid id PK
    uuid risk_result_id FK
    varchar criterion_key
    boolean is_met
    jsonb supporting_entry_ids
  }
  evidence_items {
    uuid id PK
    uuid risk_result_id FK
    varchar direction
    text label
    uuid source_timeline_entry_id FK
    boolean is_conflicting_label
  }
  suggested_workup_items {
    uuid id PK
    uuid risk_result_id FK
    varchar item_name
    text reasoning
  }
  clinician_decisions {
    uuid id PK
    uuid persona_id FK
    varchar decision
    text reason
    uuid session_id FK
    timestamptz created_at
  }
  workup_outcomes {
    uuid id PK
    uuid persona_id FK
    varchar outcome
    text details
    text patient_update_text
    timestamptz recorded_at
  }
  model_artifacts {
    uuid id PK
    varchar version
    varchar s3_key
    jsonb feature_list
    timestamptz trained_at
  }
  invites {
    uuid id PK
    uuid persona_id FK
    varchar target_view
    varchar token_hash
    boolean is_share_link
    timestamptz expires_at
  }
  sessions {
    uuid id PK
    uuid persona_id FK
    varchar role
    varchar token_hash
    timestamptz expires_at
    timestamptz revoked_at
  }
  personas ||--o{ fhir_resources : "one-to-many"
  personas ||--o{ claims : "one-to-many"
  personas ||--o{ intake_answers : "one-to-many"
  personas ||--o{ timeline_entries : "one-to-many"
  timeline_entries ||--o{ imaging_findings : "one-to-many"
  personas ||--o{ risk_results : "one-to-many"
  risk_results ||--o{ criteria_results : "one-to-many"
  risk_results ||--o{ evidence_items : "one-to-many"
  risk_results ||--o{ suggested_workup_items : "one-to-many"
  timeline_entries ||--o{ evidence_items : "one-to-many"
  personas ||--o{ clinician_decisions : "one-to-many"
  personas ||--o{ workup_outcomes : "one-to-many"
  personas ||--o{ invites : "one-to-many"
  personas ||--o{ sessions : "one-to-many"
```
<!-- sdlc:auto:end er-diagram -->
