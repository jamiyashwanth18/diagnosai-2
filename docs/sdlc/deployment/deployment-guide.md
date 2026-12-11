# Deployment Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start how-it-deploys -->
Pushes to `main` run `.github/workflows/deploy.yml`, which builds the API image (if there is a backend) and deploys the SPA to AWS Amplify. Commits touching only `docs/sdlc/**` don't deploy. Deployments can also be started from the platform's Deployment tab.
<!-- sdlc:auto:end how-it-deploys -->

<!-- sdlc:auto:start environments -->
| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| spa-cdn | S3 static hosting + CloudFront | React 19 static build | CDN edge cache | dev |
| api-service | ECS Fargate (FastAPI) | Python 3.12 / FastAPI 0.115 / Uvicorn | 1 task (PoC, no load testing per NFR-012) | dev |
| worker-service | ECS Fargate (pipeline worker) | Python 3.12 / RQ worker | 1 task | dev |
| postgres | Amazon RDS for PostgreSQL 16 | PostgreSQL 16 | single db.t-class instance | dev |
| redis | Redis container (redis:7-alpine) on ECS | Redis 7 | single container | dev |
| s3-bucket | Amazon S3 | Object storage | managed | dev |
| claude-api | Anthropic Claude API | Hosted SaaS | managed | dev |
<!-- sdlc:auto:end environments -->

<!-- sdlc:auto:start live -->
**Frontend URL:** https://pa6a715bf3c43.d3j61xaup4zgrx.amplifyapp.com

**Backend URL:** https://44-253-123-43.sslip.io/apps/a6a715bf3c43/

**Database:** PostgreSQL · app

**Version:** 9dad84294d29

**Commit:** `9dad842`

**Finished:** 2026-12-11
<!-- sdlc:auto:end live -->

<!-- sdlc:auto:start topology -->
```mermaid
graph LR
  n_spa_cdn["spa-cdn<br/>S3 static hosting + CloudFront"]
  n_api_service["api-service<br/>ECS Fargate (FastAPI)"]
  n_worker_service["worker-service<br/>ECS Fargate (pipeline worker)"]
  n_postgres["postgres<br/>Amazon RDS for PostgreSQL 16"]
  n_redis["redis<br/>Redis container (redis:7-alpine) on ECS"]
  n_s3_bucket["s3-bucket<br/>Amazon S3"]
  n_claude_api["claude-api<br/>Anthropic Claude API"]
  n_spa_cdn -->|"HTTPS"| n_api_service
  n_api_service -->|"TCP/TLS"| n_postgres
  n_api_service -->|"TCP"| n_redis
  n_api_service -->|"HTTPS"| n_s3_bucket
  n_api_service -->|"HTTPS"| n_claude_api
  n_worker_service -->|"TCP/TLS"| n_postgres
  n_worker_service -->|"TCP"| n_redis
  n_worker_service -->|"HTTPS"| n_s3_bucket
  n_worker_service -->|"HTTPS"| n_claude_api
```
<!-- sdlc:auto:end topology -->
