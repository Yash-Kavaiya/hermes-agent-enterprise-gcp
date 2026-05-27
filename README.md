# Hermes Agent Enterprise GCP

Enterprise starter platform for running Hermes Agent on Google Cloud with:
- employee-aware RBAC
- approval workflow for senior/manager review
- session and file sharing policies
- Kubernetes deployment on GKE
- GitHub Actions delivery to Google Cloud
- observability for application and infrastructure

## What this repository gives you
- FastAPI control plane API (`apps/api`)
- Hermes worker service for approved agent session execution (`apps/api/app/worker.py`)
- React/Vite operations dashboard (`apps/web`)
- GKE manifests with dev/prod overlays (`deploy/k8s`)
- Observability assets for OpenTelemetry + Prometheus/Grafana (`deploy/observability`)
- Terraform bootstrap for GCP foundations (`infra/terraform`)
- GitHub Actions CI and GKE deployment workflows (`.github/workflows`)

## Enterprise capabilities modeled in code
1. Employee roles
   - employee
   - senior
   - manager
   - admin
   - platform_admin

2. Approval policy
   - medium risk or elevated capabilities from employees route to seniors
   - high-risk runs route to managers
   - critical runs route to platform admins
   - approvals are stored and auditable

3. Session + file sharing
   - sharing depends on owner, target employee/role/department, and classification
   - classifications: public, internal, confidential, restricted
   - restricted sharing requires elevated roles

4. Observability
   - `/metrics` endpoint on API
   - OpenTelemetry instrumentation hooks in API
   - kube-prometheus-stack values + Grafana dashboard starter
   - OTEL collector config for centralized telemetry collection

## Architecture
```text
React/Vite Web UI
        |
        v
FastAPI Control Plane  ---> Cloud SQL Postgres
        |
        +--> Approval Policy Engine
        |
        +--> Share Policy Engine
        |
        +--> Worker Queue State
                    |
                    v
             Hermes Worker Service
                    |
                    v
               Hermes CLI / Mock Runner
                    |
                    v
          GCS / Local Artifact Storage
```

## Authentication model
Production assumption:
- GKE ingress is protected by Google Identity-Aware Proxy (IAP)
- app reads `X-Goog-Authenticated-User-Email` and maps it to employee records

Local development:
- app accepts `X-Debug-Email` when `AUTO_PROVISION_EMPLOYEES=true`

## Quick start
### 1. API
```bash
cd apps/api
uv venv
source .venv/bin/activate
uv pip install -e .[dev]
uvicorn app.main:app --reload --port 8080
```

### 2. Worker
```bash
cd apps/api
source .venv/bin/activate
python -m app.worker
```

### 3. Web
```bash
cd apps/web
npm install
npm run dev
```

### 4. Local all-in-one with Docker Compose
```bash
docker compose up --build
```

## Key local URLs
- API: http://localhost:8080
- API docs: http://localhost:8080/docs
- Web: http://localhost:5173
- Prometheus/Grafana: install from `deploy/observability/` in cluster

## Repo map
```text
apps/
  api/                  FastAPI control plane + worker + tests
  web/                  React/Vite employee portal
.github/workflows/      CI and deploy pipelines
deploy/k8s/             Kubernetes base + overlays
deploy/observability/   OTEL collector + Grafana/Prometheus assets
infra/terraform/        GCP bootstrap infra
docs/                   spec, plan, ADRs, runbooks, security notes
scripts/                helper scripts for GCP/GitHub bootstrap
```

## GitHub Actions deployment model
The deploy workflow uses Google Workload Identity Federation.

Required GitHub repository variables:
- `GCP_PROJECT_ID`
- `GKE_CLUSTER`
- `GKE_REGION`
- `GAR_REGION`
- `GAR_REPOSITORY`
- `K8S_NAMESPACE` (example: `hermes-enterprise`)

Required GitHub repository secrets:
- `GCP_WIF_PROVIDER`
- `GCP_DEPLOY_SERVICE_ACCOUNT`
- `DATABASE_URL`
- `OTEL_BACKEND_OTLP_ENDPOINT`
- `GOOGLE_OAUTH_CLIENT_ID`
- `GOOGLE_OAUTH_CLIENT_SECRET`
- `HERMES_MODEL_PROVIDER`
- `HERMES_MODEL_NAME`

Optional GitHub repository secrets:
- `GCS_BUCKET_NAME`
- `HERMES_BASE_URL`
- `HERMES_API_KEY`

## GCP production prerequisites
1. Create GKE cluster, Artifact Registry repo, Cloud SQL Postgres, GCS artifact bucket
2. Create Workload Identity Federation pool/provider for GitHub
3. Bind GitHub deploy service account to the WIF provider
4. Configure IAP/HTTPS ingress for the web + API endpoints
5. Apply Kubernetes secrets and deploy workload manifests

See:
- `infra/terraform/`
- `docs/operations/deployment-runbook.md`
- `scripts/bootstrap-wif.sh`

## Notes about Hermes runtime
This repository supports two execution modes:
- `mock`: safe default for local development and demo workflows
- `cli`: production mode that runs Hermes CLI per employee profile boundary

To use real Hermes execution in the worker:
- install Hermes into the worker image or base runtime
- provide model/provider secrets through environment variables
- set `HERMES_EXECUTION_MODE=cli`

Official Hermes install reference:
- https://github.com/NousResearch/hermes-agent

## Validation commands
```bash
cd apps/api && pytest -q
cd apps/web && npm run build
kubectl kustomize deploy/k8s/overlays/prod >/tmp/hermes-enterprise.yaml
cd infra/terraform && terraform init -backend=false && terraform validate
```

## Important starter limitation
This is an enterprise-ready starter repository. It intentionally gives you:
- secure structure
- policy engine scaffolding
- deployment assets
- observability wiring

You should still extend it for:
- full SSO/IAP brand configuration
- stronger database migrations
- signed URL download flows
- Kubernetes Job isolation per session
- richer frontend forms and audit timeline views
