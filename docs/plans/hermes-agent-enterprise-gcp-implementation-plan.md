# Hermes Agent Enterprise GCP Implementation Plan

> For Hermes: implement this repository as a production-ready starter monorepo with secure defaults, small vertical slices, and working deployment assets.

## Goal
Deliver a GitHub-ready repository named `hermes-agent-enterprise-gcp` that provides an enterprise Hermes control plane on GCP with employee roles, approval workflows, artifact/session sharing, observability, Kubernetes deployment, and GitHub Actions automation.

## Architecture Summary
- Control plane web app for employees/seniors/admins
- FastAPI backend exposing session, approval, sharing, and dashboard APIs
- Worker service that claims approved sessions and runs Hermes in mock or CLI mode
- GKE workloads for web, api, worker, and observability
- Cloud SQL, GCS, Artifact Registry, and GitHub OIDC/WIF integration

## Phase 1: Foundation and domain model
### Task 1: Establish repository layout
Acceptance:
- Root folders exist for apps, deploy, infra, docs, workflows, scripts
- Root README, `.gitignore`, `.env.example`, and Makefile exist
Verify:
- `find . -maxdepth 2 -type d | sort`

### Task 2: Write specification and ADRs
Acceptance:
- Spec file exists under `docs/specs/`
- At least one ADR captures the GKE + IAP + worker architecture decision
Verify:
- `test -f docs/specs/hermes-agent-enterprise-gcp-spec.md`
- `test -f docs/decisions/ADR-001-enterprise-platform-architecture.md`

### Task 3: Define backend enums, models, schemas
Acceptance:
- Employee, agent session, approval decision, artifact, and share structures exist
- Risk, status, role, permission, and classification enums are explicit
Verify:
- `cd apps/api && pytest -q`

## Phase 2: Core backend behavior
### Task 4: Implement employee identity + auth dependency
Acceptance:
- Backend reads employee identity from IAP-style headers in production
- Local debug fallback exists for developer testing
Verify:
- Review `apps/api/app/security.py`

### Task 5: Implement approval policy engine
Acceptance:
- Policy engine flags approval need by requester role, risk level, and requested capabilities
- Seniors/admins have differentiated behavior from employees
Verify:
- `cd apps/api && pytest tests/test_approval_policy.py -q`

### Task 6: Implement share policy engine
Acceptance:
- Session/file sharing rules depend on role, department, relationship, and data classification
- Restricted artifacts require elevated privilege
Verify:
- `cd apps/api && pytest tests/test_share_policy.py -q`

### Task 7: Implement API routers
Acceptance:
- CRUD-like flows exist for employees, sessions, approvals, sharing, and dashboard overview
- API version prefix and health endpoints exist
Verify:
- `cd apps/api && python -m py_compile $(find app -name '*.py')`

### Task 8: Implement worker and Hermes runner abstraction
Acceptance:
- Approved queued sessions can be claimed and executed
- Mock mode works without Hermes CLI
- CLI mode is documented for production
Verify:
- Inspect `apps/api/app/worker.py` and `apps/api/app/services/hermes_runner.py`

## Phase 3: Frontend and UX
### Task 9: Build enterprise dashboard shell
Acceptance:
- React app renders overview cards, sessions table, approvals table, and sharing guidance
- App consumes backend endpoints via one API client module
Verify:
- `cd apps/web && npm run build`

### Task 10: Provide operator-focused copy and empty states
Acceptance:
- UI communicates approval and sharing behavior clearly
- Employees understand what seniors/admins can approve
Verify:
- Review built app components

## Phase 4: Platform engineering
### Task 11: Add Dockerfiles and local run assets
Acceptance:
- API and web Dockerfiles exist
- Local developer commands are documented
Verify:
- `test -f apps/api/Dockerfile`
- `test -f apps/web/Dockerfile`

### Task 12: Add Kubernetes manifests
Acceptance:
- Namespace, deployments, services, ingress, autoscaling, service account, network policy, and kustomize overlays exist
- API and worker support Cloud SQL Auth Proxy sidecar pattern
Verify:
- `kubectl kustomize deploy/k8s/overlays/prod >/tmp/hermes-enterprise-k8s.yaml`

### Task 13: Add observability stack assets
Acceptance:
- OpenTelemetry collector config exists
- Prometheus/Grafana values and dashboard JSON exist
- API exposes `/metrics`
Verify:
- `grep -R "otel" -n deploy/observability apps/api/app`

### Task 14: Add Terraform bootstrap
Acceptance:
- Terraform provisions Artifact Registry, GCS bucket, Cloud SQL, GKE, service account, and GitHub WIF resources
- Example tfvars file exists
Verify:
- `cd infra/terraform && terraform fmt -check && terraform validate`

### Task 15: Add GitHub Actions CI/CD
Acceptance:
- CI validates API tests, web build, Terraform formatting/validation, and kustomize render
- Deploy workflow authenticates to GCP via WIF, builds/pushes images, then deploys to GKE
Verify:
- Review `.github/workflows/ci.yml`
- Review `.github/workflows/deploy-gke.yml`

## Phase 5: Finalization
### Task 16: Push repository to GitHub
Acceptance:
- Local git repo initialized and committed
- GitHub repo created and pushed under user account
Verify:
- `git remote -v`
- `git status --short`

## Risks and mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Hermes CLI runtime differs from mock mode | Medium | Use a runner abstraction and document production env vars clearly |
| GKE + Cloud SQL connectivity setup complexity | High | Provide Terraform, sidecar pattern, and setup docs |
| Role policy ambiguity | Medium | Encode assumptions in policy tests and docs |
| Sharing model expands later | Medium | Keep policy logic in dedicated service modules |
| Observability stack bloat | Low | Use values/config files rather than custom operators |

## Delivery assumptions for this implementation
- Use a practical starter implementation with strong structure over exhaustive enterprise feature depth
- Prefer secure defaults and documented extension points
- Treat IAP header identity as the default enterprise auth integration
