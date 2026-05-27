variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "Default GCP region"
  type        = string
  default     = "us-central1"
}

variable "gke_cluster_name" {
  description = "GKE cluster name"
  type        = string
  default     = "hermes-enterprise"
}

variable "node_machine_type" {
  type    = string
  default = "e2-standard-4"
}

variable "node_max_count" {
  type    = number
  default = 5
}

variable "gar_region" {
  description = "Artifact Registry region"
  type        = string
  default     = "us-central1"
}

variable "gar_repository" {
  description = "Artifact Registry repo name"
  type        = string
  default     = "hermes-enterprise"
}

variable "db_tier" {
  description = "Cloud SQL instance tier"
  type        = string
  default     = "db-g1-small"
}

variable "github_repo" {
  description = "GitHub repo for WIF binding, e.g. Yash-Kavaiya/hermes-agent-enterprise-gcp"
  type        = string
}
