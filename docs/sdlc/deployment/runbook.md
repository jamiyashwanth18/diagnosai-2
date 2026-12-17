# Runbook

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start health -->
- Backend: `https://44-253-123-43.sslip.io/apps/a6a715bf3c43/health`
- Frontend: https://pa6a715bf3c43.d3j61xaup4zgrx.amplifyapp.com
<!-- sdlc:auto:end health -->

<!-- sdlc:auto:start deploy -->
Push to `main` to run `.github/workflows/deploy.yml`, or start a deployment from the platform's Deployment tab.
<!-- sdlc:auto:end deploy -->

<!-- sdlc:auto:start rollback -->
Redeploy the last good version from the platform's Deployment tab, or revert the offending commit on `main` — the workflow redeploys.

**Last live version:** cd3c7c8caf76 (`cd3c7c8`)
<!-- sdlc:auto:end rollback -->

<!-- sdlc:auto:start recent-failures -->
| Date | Version | Summary |
|---|---|---|
| 2026-12-16 | 06c12f4d61b2 | The deploy workflow did not finish successfully. Its log on GitHub says what stopped it. |
<!-- sdlc:auto:end recent-failures -->

## Contacts and escalation

_Add on-call contacts here — this section is never overwritten._
