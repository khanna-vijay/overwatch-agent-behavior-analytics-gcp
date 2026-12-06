output "spanner_instance" { value = google_spanner_instance.bi.name }
output "bigtable_instance" { value = google_bigtable_instance.bi.name }
output "artifact_registry" { value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.containers.repository_id}" }
