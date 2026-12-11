<!-- sdlc:auto:start adr -->
# ADR-0002: Use FastAPI 0.115 for Backend

Status: Accepted  
Date: 2026-12-11

## Context and Problem Statement

Which Backend technology does the project use? Decided in architecture v1.

## Considered Options

- FastAPI 0.115
- Flask
- Django REST Framework

## Decision Outcome

Chosen option: FastAPI 0.115, because The core work is Python: training the boosted-tree model, running the ASAS/SPARTAN rules, parsing FHIR R4 bundles and calling Claude all live in one FastAPI 0.115 service with no language boundary, and it serves the JSON the React screens need. The light tabular compute makes the under-60-second ingest-to-summary target comfortable.

## Consequences

Async endpoints plus a background worker add some operational pieces, but the queue keeps the UI responsive during the multi-step pipeline.
<!-- sdlc:auto:end adr -->