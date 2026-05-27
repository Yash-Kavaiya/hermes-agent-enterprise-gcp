terraform {
  required_version = ">= 1.7"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.30"
    }
  }
  backend "gcs" {
    bucket = "REPLACE_WITH_YOUR_TFSTATE_BUCKET"
    prefix = "hermes-enterprise/terraform"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ── VPC ──────────────────────────────────────────────────────────────────────
resource "google_compute_network" "hermes_vpc" {
  name                    = "hermes-enterprise-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "hermes_subnet" {
  name          = "hermes-gke-subnet"
  ip_cidr_range = "10.10.0.0/20"
  region        = var.region
  network       = google_compute_network.hermes_vpc.id

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = "10.20.0.0/16"
  }
  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = "10.30.0.0/20"
  }
}

# ── GKE Cluster ───────────────────────────────────────────────────────────────
resource "google_container_cluster" "hermes" {
  name     = var.gke_cluster_name
  location = var.region

  network    = google_compute_network.hermes_vpc.self_link
  subnetwork = google_compute_subnetwork.hermes_subnet.self_link

  remove_default_node_pool = true
  initial_node_count       = 1

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = "172.16.0.0/28"
  }
}

resource "google_container_node_pool" "hermes_nodes" {
  name     = "hermes-node-pool"
  cluster  = google_container_cluster.hermes.name
  location = var.region

  node_config {
    machine_type    = var.node_machine_type
    service_account = google_service_account.hermes_gke_nodes.email
    oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
  }

  autoscaling {
    min_node_count = 1
    max_node_count = var.node_max_count
  }
}

# ── Service Accounts ─────────────────────────────────────────────────────────
resource "google_service_account" "hermes_gke_nodes" {
  account_id   = "hermes-gke-nodes"
  display_name = "Hermes GKE Node SA"
}

resource "google_service_account" "hermes_workload" {
  account_id   = "hermes-enterprise"
  display_name = "Hermes Enterprise Workload SA"
}

resource "google_service_account" "hermes_deploy" {
  account_id   = "hermes-deploy"
  display_name = "Hermes GitHub Actions Deploy SA"
}

# Workload Identity binding — K8s SA -> GCP SA
resource "google_service_account_iam_member" "workload_identity" {
  service_account_id = google_service_account.hermes_workload.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[hermes-enterprise/hermes-enterprise]"
}

# ── IAM for hermes_workload SA ────────────────────────────────────────────────
resource "google_project_iam_member" "hermes_gcs" {
  project = var.project_id
  role    = "roles/storage.objectAdmin"
  member  = "serviceAccount:${google_service_account.hermes_workload.email}"
}

resource "google_project_iam_member" "hermes_sql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.hermes_workload.email}"
}

# ── IAM for deploy SA ────────────────────────────────────────────────────────
resource "google_project_iam_member" "deploy_gke" {
  project = var.project_id
  role    = "roles/container.developer"
  member  = "serviceAccount:${google_service_account.hermes_deploy.email}"
}

resource "google_project_iam_member" "deploy_gar_push" {
  project = var.project_id
  role    = "roles/artifactregistry.writer"
  member  = "serviceAccount:${google_service_account.hermes_deploy.email}"
}

# ── Workload Identity Federation for GitHub Actions ───────────────────────────
resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github-actions-pool"
  display_name              = "GitHub Actions Pool"
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-provider"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.actor"      = "assertion.actor"
    "attribute.repository" = "assertion.repository"
  }
  attribute_condition = "assertion.repository == \"${var.github_repo}\""
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "github_wif_binding" {
  service_account_id = google_service_account.hermes_deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repo}"
}

# ── Artifact Registry ────────────────────────────────────────────────────────
resource "google_artifact_registry_repository" "hermes" {
  location      = var.gar_region
  repository_id = var.gar_repository
  format        = "DOCKER"
}

# ── Cloud SQL Postgres ────────────────────────────────────────────────────────
resource "google_sql_database_instance" "hermes_pg" {
  name             = "hermes-enterprise-pg"
  database_version = "POSTGRES_15"
  region           = var.region
  deletion_protection = true

  settings {
    tier = var.db_tier
    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.hermes_vpc.self_link
    }
    backup_configuration {
      enabled    = true
      start_time = "03:00"
    }
  }
}

resource "google_sql_database" "hermes_db" {
  name     = "hermes_enterprise"
  instance = google_sql_database_instance.hermes_pg.name
}

# ── GCS Artifacts Bucket ─────────────────────────────────────────────────────
resource "google_storage_bucket" "artifacts" {
  name          = "${var.project_id}-hermes-artifacts"
  location      = var.region
  force_destroy = false

  uniform_bucket_level_access = true
  versioning { enabled = true }

  lifecycle_rule {
    condition { age = 365 }
    action { type = "Delete" }
  }
}
