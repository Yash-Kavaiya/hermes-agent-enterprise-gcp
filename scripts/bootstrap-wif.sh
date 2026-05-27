#!/usr/bin/env bash
# bootstrap-wif.sh — one-time setup of Workload Identity Federation for GitHub Actions
# Usage: ./scripts/bootstrap-wif.sh --project YOUR_PROJECT --repo Yash-Kavaiya/hermes-agent-enterprise-gcp
set -euo pipefail

PROJECT_ID=""
GITHUB_REPO=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --project) PROJECT_ID="$2"; shift 2 ;;
    --repo)    GITHUB_REPO="$2"; shift 2 ;;
    *) echo "Unknown arg: $1"; exit 1 ;;
  esac
done

[[ -z "$PROJECT_ID" || -z "$GITHUB_REPO" ]] && echo "Usage: $0 --project PROJECT --repo ORG/REPO" && exit 1

echo "=== Step 1: Enable required APIs ==="
gcloud services enable \
  container.googleapis.com \
  sqladmin.googleapis.com \
  artifactregistry.googleapis.com \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  cloudresourcemanager.googleapis.com \
  --project="$PROJECT_ID"

echo "=== Step 2: Create deploy service account ==="
gcloud iam service-accounts create hermes-deploy \
  --display-name="Hermes GitHub Actions Deploy SA" \
  --project="$PROJECT_ID" 2>/dev/null || echo "SA already exists"

DEPLOY_SA="hermes-deploy@${PROJECT_ID}.iam.gserviceaccount.com"

echo "=== Step 3: Grant permissions ==="
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$DEPLOY_SA" \
  --role="roles/container.developer"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$DEPLOY_SA" \
  --role="roles/artifactregistry.writer"

echo "=== Step 4: Create WIF pool ==="
gcloud iam workload-identity-pools create "github-actions-pool" \
  --project="$PROJECT_ID" \
  --location="global" \
  --display-name="GitHub Actions Pool" 2>/dev/null || echo "Pool already exists"

POOL_NAME="projects/$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')/locations/global/workloadIdentityPools/github-actions-pool"

echo "=== Step 5: Create WIF provider ==="
gcloud iam workload-identity-pools providers create-oidc "github-provider" \
  --project="$PROJECT_ID" \
  --location="global" \
  --workload-identity-pool="github-actions-pool" \
  --display-name="GitHub Provider" \
  --attribute-mapping="google.subject=assertion.sub,attribute.actor=assertion.actor,attribute.repository=assertion.repository" \
  --attribute-condition="assertion.repository == '${GITHUB_REPO}'" \
  --issuer-uri="https://token.actions.githubusercontent.com" 2>/dev/null || echo "Provider already exists"

PROVIDER_NAME="$POOL_NAME/providers/github-provider"

echo "=== Step 6: Bind deploy SA to WIF provider ==="
gcloud iam service-accounts add-iam-policy-binding "$DEPLOY_SA" \
  --project="$PROJECT_ID" \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/${POOL_NAME}/attribute.repository/${GITHUB_REPO}"

echo ""
echo "=== Setup complete! Copy these into GitHub Actions secrets/variables: ==="
echo ""
echo "GCP_WIF_PROVIDER:          $PROVIDER_NAME"
echo "GCP_DEPLOY_SERVICE_ACCOUNT: $DEPLOY_SA"
echo "GCP_PROJECT_ID:            $PROJECT_ID"
echo ""
echo "Run 'terraform apply' in infra/terraform/ to provision GKE cluster, Cloud SQL, GCS, and Artifact Registry."
