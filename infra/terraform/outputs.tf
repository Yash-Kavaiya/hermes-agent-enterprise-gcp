output "gke_cluster_name" {
  value = google_container_cluster.hermes.name
}

output "wif_provider" {
  description = "WIF provider resource name — set as GCP_WIF_PROVIDER in GitHub secrets"
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "deploy_sa_email" {
  description = "Deploy SA email — set as GCP_DEPLOY_SERVICE_ACCOUNT in GitHub secrets"
  value       = google_service_account.hermes_deploy.email
}

output "artifact_registry_url" {
  value = "${var.gar_region}-docker.pkg.dev/${var.project_id}/${var.gar_repository}"
}

output "artifacts_bucket" {
  value = google_storage_bucket.artifacts.name
}

output "sql_instance_connection_name" {
  value = google_sql_database_instance.hermes_pg.connection_name
}
