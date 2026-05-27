# Spec: Hermes Agent Enterprise GCP

## Objective
Build an enterprise-grade platform around Hermes Agent for Google Cloud that lets employees securely run AI agent sessions with role-aware approvals, employee-scoped file/session sharing, centralized observability, and Kubernetes-based deployment on GKE.

Primary users:
- Employees who run Hermes-backed agent sessions for day-to-day work
- Seniors and managers who approve high-risk or higher-cost runs
- Platform administrators who govern policy, observability, and infrastructure

Success means:
- Employees can create agent sessions through a secure web/API layer
- Risky runs automatically pause for senior/manager approval
- Session artifacts and files can be shared according to employee role and data classification
- Platform components deploy to GKE through GitHub Actions
- Monitoring, metrics, traces, and logs exist for application + infrastructure operations

## Assumptions
1. Enterprise identity comes from Google Workspace / GCP Identity-Aware Proxy headers.
2. Production runs on GKE with Artifact Registry, Cloud SQL Postgres, and a GCS bucket for shared artifacts.
3. Hermes execution is isolated per employee by worker process/profile boundary.
4. Logs go to GKE/Cloud Logging, metrics go to Prometheus/Grafana, and traces flow through OpenTelemetry.
5. The first delivery is a production-ready starter platform, not a fully finished multi-tenant SaaS.

## Tech Stack
- Frontend: React + Vite + TypeScript
- Backend API: FastAPI + SQLAlchemy + Pydantic Settings
- Worker: Python worker polling approved sessions and invoking Hermes CLI or mock mode
- Database: PostgreSQL in production, SQLite for local dev/tests
- Artifact storage: GCS in production, local path in development
- Container orchestration: GKE (Kubernetes)
- CI/CD: GitHub Actions + Workload Identity Federation to GCP
- Observability: OpenTelemetry Collector + kube-prometheus-stack + Grafana dashboard
- Infra bootstrap: Terraform for core GCP resources

## Commands
### Root
- Create local Python env for API: `cd apps/api && uv venv && source .venv/bin/activate && uv pip install -e .[dev]`
- Run API locally: `cd apps/api && uvicorn app.main:app --reload --port 8080`
- Run worker locally: `cd apps/api && python -m app.worker`
- Run web locally: `cd apps/web && npm install && npm run dev`
- Run API tests: `cd apps/api && pytest -q`
- Build web app: `cd apps/web && npm run build`
- Render prod kustomize: `kubectl kustomize deploy/k8s/overlays/prod`
- Terraform plan: `cd infra/terraform && terraform init && terraform plan -var-file=terraform.tfvars`

## Project Structure
- `apps/api/` — FastAPI backend, domain policies, worker, tests
- `apps/web/` — React admin/employee portal
- `deploy/k8s/` — Kubernetes base manifests and overlays
- `deploy/observability/` — OpenTelemetry + Prometheus/Grafana configs
- `infra/terraform/` — GCP bootstrap resources
- `.github/workflows/` — CI and deployment pipelines
- `docs/specs/` — solution specification
- `docs/plans/` — implementation plan
- `docs/decisions/` — ADRs
- `docs/operations/` — deployment and operations runbooks
- `docs/security/` — RBAC, approvals, sharing, policy notes

## Code Style
### Python
- Python 3.11+
- Typed functions, dataclass or Pydantic models for boundaries
- Thin routers, business logic in services
- Explicit enums for roles/status/risk/data classification

Example:
```python
class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"
```

### TypeScript / React
- Functional components only
- Small reusable dashboard cards
- Fetch wrappers centralized in `src/api.ts`
- Keep UI simple, dark enterprise control-plane feel

Example:
```ts
export async function fetchDashboardOverview(baseUrl: string): Promise<DashboardOverview> {
  const response = await fetch(`${baseUrl}/api/v1/dashboard/overview`);
  if (!response.ok) throw new Error(`Dashboard request failed: ${response.status}`);
  return response.json() as Promise<DashboardOverview>;
}
```

## Testing Strategy
- Python unit tests for approval policy and share policy
- Python API smoke tests can be added later around core routes
- Web app validated through TypeScript build
- Kubernetes manifests validated by rendering kustomize in CI
- Terraform validated with `terraform fmt -check` and `terraform validate`

## Boundaries
### Always
- Enforce role and ownership checks at API boundaries
- Require approval for risky sessions according to policy engine
- Emit metrics/traces for session lifecycle and approval lifecycle
- Keep secrets out of git; use GitHub/GCP secret stores
- Separate development-safe mock Hermes execution from production CLI execution

### Ask First
- Switching from IAP header-based auth to Okta/Azure AD direct auth
- Enabling unrestricted cross-department sharing
- Allowing critical sessions without human approval
- Replacing Cloud SQL / GKE topology with another cloud runtime

### Never
- Commit live credentials or service-account keys
- Allow employees to impersonate higher roles through request payloads
- Trust client-side role or share-policy enforcement
- Share restricted artifacts without policy/approval checks

## Success Criteria
- Employees, sessions, approvals, artifacts, and shares exist as first-class domain models
- Policy engine automatically determines when approval is required
- Worker can execute approved Hermes sessions in mock or CLI mode
- Web dashboard displays platform overview, sessions, approvals, and sharing model
- CI builds images and can deploy manifests to GKE with GCP OIDC/WIF
- Terraform provisions the base GCP resources needed for the platform
- Observability configuration exists for app metrics, traces, and dashboards

## Source References
- Hermes Agent install and CLI overview: https://github.com/NousResearch/hermes-agent
- Google GitHub auth action (WIF): https://github.com/google-github-actions/auth
- Google GKE deployment action guidance: https://github.com/google-github-actions/deploy-gke
- OpenTelemetry FastAPI instrumentation: https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation/opentelemetry-instrumentation-fastapi

## Open Questions
- Should approvals be single-step (senior/manager) or multi-step for critical sessions?
- Should file sharing eventually use signed URLs, in-app download proxying, or both?
- Should Hermes sessions run as Kubernetes Jobs for stronger isolation in phase 2?
