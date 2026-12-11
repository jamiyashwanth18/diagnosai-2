<!-- sdlc:auto:start adr -->
# ADR-0003: Use PostgreSQL 16 for Database

Status: Accepted  
Date: 2026-12-11

## Context and Problem Statement

Which Database technology does the project use? Decided in architecture v1.

## Considered Options

- PostgreSQL 16
- MySQL 8
- MongoDB

## Decision Outcome

Chosen option: PostgreSQL 16, because Real foreign keys let every flag and timeline item trace back to the exact source record, claim or intake answer, and JSONB stores the raw FHIR bundles alongside the normalized scored fields. No separate search or vector service is needed for this PoC.

## Consequences

Strict relational modeling takes more upfront schema work than a document store, but it is exactly what provenance traceability requires.
<!-- sdlc:auto:end adr -->