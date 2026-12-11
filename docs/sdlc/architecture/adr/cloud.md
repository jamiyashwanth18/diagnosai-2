<!-- sdlc:auto:start adr -->
# ADR-0004: Use AWS for Cloud

Status: Accepted  
Date: 2026-12-11

## Context and Problem Statement

Which Cloud technology does the project use? Decided in architecture v1.

## Considered Options

- AWS
- Google Cloud
- Azure

## Decision Outcome

Chosen option: AWS, because One AWS account hosts the FastAPI service (ECS Fargate), PostgreSQL 16 (RDS), Redis (container) and S3 for bundles and exports on synthetic-only data, with no HIPAA/BAA setup now and headroom to sign a BAA and meet SOC 2 in a later real-data phase.

## Consequences

Managed AWS services carry some fixed cost even at PoC scale; acceptable for a credible demo environment that does not block the later production path.
<!-- sdlc:auto:end adr -->