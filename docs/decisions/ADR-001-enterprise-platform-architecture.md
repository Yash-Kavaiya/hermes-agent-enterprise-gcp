# ADR-001: Enterprise platform architecture for Hermes on GCP

## Status
Accepted

## Date
2026-05-27

## Context
The platform must let enterprise employees use Hermes Agent in a controlled environment with:
- employee identity and role mapping
- approval gates for higher-risk runs
- employee-aware sharing of sessions and artifacts
- centralized observability
- Kubernetes deployment on Google Cloud
- GitHub Actions automation for build and release

## Decision
Use the following architecture:
- React/Vite web control plane for employees and approvers
- FastAPI backend for policy decisions, metadata, and APIs
- Dedicated worker process for queued Hermes session execution
- GKE as the runtime platform
- Cloud SQL Postgres for metadata
- GCS bucket for shared artifact storage
- IAP/Google Workspace identity passed to the app through trusted headers
- OpenTelemetry + Prometheus/Grafana for observability
- GitHub Actions with Workload Identity Federation for deployment

## Why this decision
- GKE matches the Kubernetes deployment requirement
- Worker separation gives a clean place to enforce approval before execution
- IAP avoids building custom enterprise login flows in the first phase
- Cloud SQL and GCS are operationally standard on GCP
- WIF removes the need for long-lived GitHub service-account keys
- OpenTelemetry keeps the system observability-vendor friendly

## Alternatives considered
### 1. Run Hermes directly in a monolithic web server
Rejected because agent execution, approval state transitions, and web latency concerns should not share one process boundary.

### 2. Use serverless only (Cloud Run instead of GKE)
Rejected because the user explicitly requested Kubernetes and full-cluster observability.

### 3. Self-managed authentication inside the app
Rejected for phase 1 because enterprise identity already exists in Google Workspace and can be enforced earlier via IAP.

### 4. Deploy Grafana/Prometheus only, without OpenTelemetry
Rejected because traces and cross-service visibility are important for session lifecycle debugging.

## Consequences
Positive:
- Clean separation of control plane and execution plane
- Easier policy testing and future worker isolation improvements
- Strong GCP-native deployment story

Trade-offs:
- More moving parts than a simple monolith
- Initial setup requires GCP IAM, WIF, Cloud SQL, and GKE knowledge
- IAP assumptions must be revisited if the enterprise uses a different IdP pattern later
