<!-- sdlc:auto:start adr -->
# ADR-0001: Use React 19 for Frontend

Status: Accepted  
Date: 2026-12-11

## Context and Problem Statement

Which Frontend technology does the project use? Decided in architecture v1.

## Considered Options

- React 19
- Vue 3
- Angular

## Decision Outcome

Chosen option: React 19, because One React 19 codebase delivers all three surfaces — the one-question-per-screen mobile-web intake, the clinician worklist and case summary, and the animated odyssey replay — sharing the timeline and evidence components between patient and clinician views. It reads VITE_API_BASE_URL and sends Authorization: Bearer on every call.

## Consequences

A SPA needs client routing and its own build/deploy to the CDN origin; this is accepted since the surfaces are rich and interactive. Patient surfaces must enforce the no-score/no-disease rule in the UI layer.
<!-- sdlc:auto:end adr -->